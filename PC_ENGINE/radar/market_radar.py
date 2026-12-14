from __future__ import annotations

import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import Lock
from typing import Any

import ccxt

from PC_ENGINE.exchanges.ccxt_client import configure_ccxt_transport

from PC_ENGINE.market_events.jsonl_store import append_bounded_jsonl


@dataclass(frozen=True)
class VenueSnapshot:
    exchange: str
    symbol: str
    price: float
    bid: float
    ask: float
    volume: float
    exchange_ts_ms: int | None
    local_ts_ms: int
    # Deprecated compatibility field: never infer exchange latency from clock
    # subtraction. Kept as None so old consumers fail closed rather than lie.
    latency_ms: int | None
    # Monotonic elapsed time for this REST request; not exchange/network one-way latency.
    request_duration_ms: float | None = None
    timing_quality: str = "unknown"
    observation_status: str = "usable"
    # Monotonic receive time is used only for elapsed intervals, never wall-clock comparison.
    local_monotonic_ns: int | None = None


@dataclass(frozen=True)
class LeadLagObservation:
    symbol: str
    leader: str
    follower: str
    leader_return_pct: float
    follower_return_pct: float
    leader_local_ts_ms: int
    follower_local_ts_ms: int
    lag_ms: int
    direction: str
    # Polling receive order is not proof of which venue led the market.
    evidence_status: str = "polling_order_unconfirmed"


class MarketRadar:
    """Observational cross-exchange radar.

    Never places orders. It collects public ticker snapshots and records
    *unconfirmed* lead/lag candidates. REST polling order is not treated as
    exchange event order, and wall-clock differences are not called latency.
    """

    def __init__(
        self,
        exchanges: list[str],
        symbols: list[str],
        data_dir: str | Path = "PC_ENGINE/data/radar",
        *,
        request_timeout_ms: int = 8000,
        max_persist_bytes: int = 64 * 1024 * 1024,
        max_temporal_gap_ms: int = 300_000,
        max_source_progress_skew_ms: int = 60_000,
        observation_only_recovery_samples: int = 3,
        stop_event=None,
    ):
        self.exchanges = list(dict.fromkeys(exchanges))
        self.symbols = list(dict.fromkeys(symbols))
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.clients: dict[str, Any] = {}
        self.client_locks: dict[str, Lock] = {}
        self.previous: dict[tuple[str, str], VenueSnapshot] = {}
        self.last_pressure: dict[str, float] = {}
        self.quality_rejections = 0
        self.request_attempts = 0
        self.successful_observations = 0
        self.request_errors = 0
        self.persistence_batches = 0
        self.persistence_errors = 0
        self.last_observation_ms: int | None = None
        self.per_venue_metrics = {
            name: {"attempts": 0, "successes": 0, "errors": 0, "quality_rejections": 0, "metadata_loads": 0, "metadata_errors": 0}
            for name in self.exchanges
        }
        self.metadata_loaded_venues: set[str] = set()
        self.metadata_loads = 0
        self.metadata_errors = 0
        self.request_timeout_ms = max(1000, min(60000, int(request_timeout_ms)))
        self.max_persist_bytes = max(1024, min(512 * 1024 * 1024, int(max_persist_bytes)))
        self.max_temporal_gap_ms = max(1_000, min(86_400_000, int(max_temporal_gap_ms)))
        self.max_source_progress_skew_ms = max(0, min(300_000, int(max_source_progress_skew_ms)))
        self.stale_observations = 0
        self.source_progress_ahead_observations = 0
        self.observation_only_recovery_samples = max(2, min(10, int(observation_only_recovery_samples)))
        self.observation_only_progress: dict[tuple[str, str], tuple[VenueSnapshot, int]] = {}
        self.observation_only_rebaselines = 0
        self.stop_event = stop_event
        self._build_clients()

    def _build_clients(self) -> None:
        for name in self.exchanges:
            try:
                exchange_cls = getattr(ccxt, name)
                client = exchange_cls({
                    "enableRateLimit": True,
                    "timeout": self.request_timeout_ms,
                })
                self.clients[name] = configure_ccxt_transport(client)
                self.client_locks[name] = Lock()
                # Do not perform network discovery during collector construction.
                # CCXT lazily loads market metadata on the first public request;
                # the configured timeout then bounds that work inside the worker,
                # where cooperative shutdown can observe the stop event immediately
                # after the in-flight request returns.
            except Exception as exc:
                metrics = self.per_venue_metrics.setdefault(
                    name, {"attempts": 0, "successes": 0, "errors": 0, "quality_rejections": 0, "metadata_loads": 0, "metadata_errors": 0}
                )
                metrics["transport_error_type"] = type(exc).__name__
                metrics["transport_error"] = "explicit public transport configuration rejected"
                metrics["errors"] = int(metrics.get("errors", 0)) + 1
                self.request_errors += 1
                continue

    @staticmethod
    def _safe_float(value: Any, default: float = 0.0) -> float:
        try:
            number = float(value)
            return number if math.isfinite(number) else default
        except (TypeError, ValueError):
            return default

    @classmethod
    def _validate_ticker_snapshot(
        cls,
        *,
        price: Any,
        bid: Any,
        ask: Any,
        volume: Any,
        exchange_ts_ms: Any,
    ) -> bool:
        """Fail closed on malformed venue observations before radar evidence is used."""
        try:
            values = [float(price), float(bid), float(ask), float(volume)]
        except (TypeError, ValueError):
            return False
        if not all(math.isfinite(value) for value in values):
            return False
        if values[0] <= 0 or values[3] < 0:
            return False
        bid_value, ask_value = values[1], values[2]
        if bid_value < 0 or ask_value < 0:
            return False
        if bid_value > 0 and ask_value > 0 and ask_value < bid_value:
            return False
        if exchange_ts_ms is not None:
            try:
                timestamp = float(exchange_ts_ms)
            except (TypeError, ValueError):
                return False
            if not math.isfinite(timestamp) or timestamp <= 0:
                return False
        return True

    def snapshot(self, stop_event=None) -> tuple[list[VenueSnapshot], list[LeadLagObservation]]:
        """Poll public tickers with a bounded request timeout and cooperative cancellation."""
        # Keep __new__-constructed test doubles and restored instances compatible.
        defaults = {
            "request_attempts": 0, "successful_observations": 0, "request_errors": 0,
            "persistence_batches": 0, "persistence_errors": 0, "last_observation_ms": None,
            "per_venue_metrics": {}, "metadata_loaded_venues": set(),
            "metadata_loads": 0, "metadata_errors": 0,
            "stale_observations": 0, "source_progress_ahead_observations": 0,
            "observation_only_progress": {}, "observation_only_rebaselines": 0,
            "observation_only_recovery_samples": 3,
        }
        for name, value in defaults.items():
            if not hasattr(self, name):
                setattr(self, name, value.copy() if isinstance(value, dict) else value)
        snapshots: list[VenueSnapshot] = []
        rebaseline_keys: set[tuple[str, str]] = set()
        cancellation = stop_event if stop_event is not None else getattr(self, "stop_event", None)
        for exchange_name, client in self.clients.items():
            if cancellation is not None and cancellation.is_set():
                break

            # CCXT's first fetch_* call can synchronously load market metadata
            # before making the requested ticker call. Load it as a separate,
            # bounded operation so shutdown can be observed between requests.
            if exchange_name not in self.metadata_loaded_venues:
                load_markets = getattr(client, "load_markets", None)
                if callable(load_markets):
                    client_lock = getattr(self, "client_locks", {}).get(exchange_name)
                    try:
                        metadata_started = False
                        if client_lock is None:
                            if cancellation is None or not cancellation.is_set():
                                load_markets()
                                metadata_started = True
                        else:
                            with client_lock:
                                if cancellation is None or not cancellation.is_set():
                                    load_markets()
                                    metadata_started = True
                        if not metadata_started:
                            break
                        self.metadata_loaded_venues.add(exchange_name)
                        self.metadata_loads += 1
                        venue_metrics = self.per_venue_metrics.setdefault(
                            exchange_name,
                            {"attempts": 0, "successes": 0, "errors": 0, "quality_rejections": 0},
                        )
                        venue_metrics.setdefault("metadata_loads", 0)
                        venue_metrics.setdefault("metadata_errors", 0)
                        venue_metrics["metadata_loads"] += 1
                        if cancellation is not None and cancellation.is_set():
                            break
                    except Exception:
                        self.metadata_errors += 1
                        self.request_errors += 1
                        venue_metrics = self.per_venue_metrics.setdefault(
                            exchange_name,
                            {"attempts": 0, "successes": 0, "errors": 0, "quality_rejections": 0},
                        )
                        venue_metrics["metadata_errors"] = venue_metrics.get("metadata_errors", 0) + 1
                        venue_metrics["errors"] = venue_metrics.get("errors", 0) + 1
                        # Do not retry metadata discovery once per symbol in this cycle.
                        continue

            if cancellation is not None and cancellation.is_set():
                break
            for symbol in self.symbols:
                if cancellation is not None and cancellation.is_set():
                    break
                request_start_ns = time.monotonic_ns()
                venue_metrics = self.per_venue_metrics.setdefault(
                    exchange_name, {"attempts": 0, "successes": 0, "errors": 0, "quality_rejections": 0}
                )
                for metric_name in ("attempts", "successes", "errors", "quality_rejections"):
                    venue_metrics.setdefault(metric_name, 0)
                self.request_attempts += 1
                venue_metrics["attempts"] += 1
                try:
                    client_lock = getattr(self, "client_locks", {}).get(exchange_name)
                    if client_lock is None:
                        ticker = client.fetch_ticker(symbol)
                    else:
                        with client_lock:
                            if cancellation is not None and cancellation.is_set():
                                break
                            ticker = client.fetch_ticker(symbol)
                    request_end_ns = time.monotonic_ns()
                    local_ts_ms = time.time_ns() // 1_000_000
                    request_duration_ms = max(0.0, (request_end_ns - request_start_ns) / 1_000_000)
                    price = self._safe_float(ticker.get("last"))
                    bid = self._safe_float(ticker.get("bid"))
                    ask = self._safe_float(ticker.get("ask"))
                    volume = self._safe_float(ticker.get("baseVolume"))
                    exchange_ts = ticker.get("timestamp")
                    try:
                        if isinstance(exchange_ts, bool):
                            raise ValueError("ticker_timestamp_must_not_be_boolean")
                        if isinstance(exchange_ts, str):
                            raise ValueError("ticker_timestamp_must_not_be_numeric_string")
                        if exchange_ts is not None and not isinstance(exchange_ts, (int, float)):
                            raise ValueError("ticker_timestamp_must_be_numeric")
                        timestamp_value = float(exchange_ts) if exchange_ts is not None else None
                        if timestamp_value is not None and (
                            not math.isfinite(timestamp_value) or not timestamp_value.is_integer()
                        ):
                            raise ValueError("ticker_timestamp_must_be_finite_integer_milliseconds")
                        exchange_ts_ms = int(timestamp_value) if timestamp_value is not None else None
                    except (TypeError, ValueError, OverflowError):
                        self.quality_rejections += 1
                        venue_metrics["quality_rejections"] += 1
                        continue
                    if not self._validate_ticker_snapshot(
                        price=price,
                        bid=bid,
                        ask=ask,
                        volume=volume,
                        exchange_ts_ms=exchange_ts_ms,
                    ):
                        self.quality_rejections += 1
                        venue_metrics["quality_rejections"] += 1
                        continue

                    previous = self.previous.get((exchange_name, symbol))
                    if (
                        exchange_ts_ms is not None
                        and previous is not None
                        and previous.exchange_ts_ms is not None
                        and exchange_ts_ms <= previous.exchange_ts_ms
                    ):
                        # Duplicate or out-of-order source timestamp: do not let
                        # it create a fresh return or a false lead/lag event.
                        self.quality_rejections += 1
                        venue_metrics["quality_rejections"] += 1
                        continue

                    observation_status = "usable_for_descriptive_analysis_only"
                    if (
                        exchange_ts_ms is not None
                        and previous is not None
                        and previous.exchange_ts_ms is not None
                        and previous.local_monotonic_ns is not None
                    ):
                        source_progress_ms = exchange_ts_ms - previous.exchange_ts_ms
                        receive_elapsed_ms = (request_end_ns - previous.local_monotonic_ns) / 1_000_000
                        progress_skew_ms = source_progress_ms - receive_elapsed_ms
                        max_age_ms = getattr(self, "max_temporal_gap_ms", 300_000)
                        max_progress_skew_ms = getattr(self, "max_source_progress_skew_ms", 60_000)
                        if progress_skew_ms < -max_age_ms:
                            observation_status = "stale_source_timestamp_progress_observation_only"
                            self.stale_observations = getattr(self, "stale_observations", 0) + 1
                        elif progress_skew_ms > max_progress_skew_ms:
                            observation_status = "source_timestamp_progress_ahead_observation_only"
                            self.source_progress_ahead_observations = getattr(self, "source_progress_ahead_observations", 0) + 1

                    # Rebaseline only after three consecutive observation-only samples
                    # whose internal source-time progression agrees with local elapsed time.
                    key = (exchange_name, symbol)
                    recovery = getattr(self, "observation_only_progress", {})
                    if observation_status != "usable_for_descriptive_analysis_only":
                        prior_recovery = recovery.get(key)
                        consecutive = 1
                        if prior_recovery is not None:
                            recovery_snapshot, prior_count = prior_recovery
                            consistent = False
                            if (exchange_ts_ms is not None and recovery_snapshot.exchange_ts_ms is not None
                                    and recovery_snapshot.local_monotonic_ns is not None):
                                source_delta = exchange_ts_ms - recovery_snapshot.exchange_ts_ms
                                elapsed_delta = (request_end_ns - recovery_snapshot.local_monotonic_ns) / 1_000_000
                                consistent = source_delta > 0 and elapsed_delta > 0 and abs(source_delta - elapsed_delta) <= max_progress_skew_ms
                            consecutive = prior_count + 1 if consistent else 1
                        recovery[key] = (VenueSnapshot(
                            exchange=exchange_name, symbol=symbol, price=price, bid=bid, ask=ask,
                            volume=volume, exchange_ts_ms=exchange_ts_ms, local_ts_ms=local_ts_ms,
                            latency_ms=None, request_duration_ms=round(request_duration_ms, 3),
                            timing_quality="source_timestamp_present_polling_order_unconfirmed",
                            observation_status=observation_status, local_monotonic_ns=request_end_ns,
                        ), consecutive)
                        if consecutive >= getattr(self, "observation_only_recovery_samples", 3):
                            rebaseline_keys.add(key)
                            recovery.pop(key, None)
                    else:
                        recovery.pop(key, None)
                    timing_quality = (
                        "source_timestamp_present_polling_order_unconfirmed"
                        if exchange_ts_ms is not None
                        else "source_timestamp_missing_polling_order_unconfirmed"
                    )
                    snapshots.append(
                        VenueSnapshot(
                            exchange=exchange_name,
                            symbol=symbol,
                            price=price,
                            bid=bid,
                            ask=ask,
                            volume=volume,
                            exchange_ts_ms=exchange_ts_ms,
                            local_ts_ms=local_ts_ms,
                            latency_ms=None,
                            request_duration_ms=round(request_duration_ms, 3),
                            timing_quality=timing_quality,
                            observation_status=observation_status,
                            local_monotonic_ns=request_end_ns,
                        )
                    )
                    self.successful_observations += 1
                    venue_metrics["successes"] += 1
                    self.last_observation_ms = local_ts_ms
                except Exception:
                    # Keep a failed request from becoming a synthetic zero-price observation.
                    self.request_errors += 1
                    venue_metrics["errors"] += 1
                    continue

        self.last_pressure = self._pressure_from_previous(snapshots)
        leads = self._detect_leads(snapshots)
        try:
            self._persist(snapshots, leads)
            self.persistence_batches += 1
        except Exception:
            self.persistence_errors += 1
            raise
        for snap in snapshots:
            key = (snap.exchange, snap.symbol)
            if snap.observation_status == "usable_for_descriptive_analysis_only" or key in rebaseline_keys:
                self.previous[key] = snap
                if key in rebaseline_keys:
                    self.observation_only_rebaselines = getattr(self, "observation_only_rebaselines", 0) + 1
        return snapshots, leads

    def _previous_is_fresh(self, current: VenueSnapshot, previous: VenueSnapshot) -> bool:
        """Reject derived returns across an excessive receive-time gap."""
        max_gap_ms = getattr(self, "max_temporal_gap_ms", 300_000)
        if current.local_monotonic_ns is None or previous.local_monotonic_ns is None:
            # Older in-memory/test snapshots without monotonic receive markers may
            # use same-venue source-time progression; never compare clock epochs.
            if current.exchange_ts_ms is None or previous.exchange_ts_ms is None:
                return False
            gap_ms = current.exchange_ts_ms - previous.exchange_ts_ms
        else:
            gap_ms = (current.local_monotonic_ns - previous.local_monotonic_ns) / 1_000_000
        return 0 <= gap_ms <= max_gap_ms

    def _pressure_from_previous(self, snapshots: list[VenueSnapshot]) -> dict[str, float]:
        grouped: dict[str, list[float]] = {}
        for snap in snapshots:
            if snap.observation_status not in {"usable_for_descriptive_analysis_only", "usable"}:
                continue
            prev = self.previous.get((snap.exchange, snap.symbol))
            if prev and prev.price > 0 and self._previous_is_fresh(snap, prev):
                grouped.setdefault(snap.symbol, []).append((snap.price - prev.price) / prev.price)
        return {
            symbol: round(max(-1.0, min(1.0, sum(values) / max(1, len(values)) / 0.002)), 4)
            for symbol, values in grouped.items()
        }

    def _detect_leads(self, current: list[VenueSnapshot]) -> list[LeadLagObservation]:
        """Create investigation candidates, never a confirmed leader/follower claim.

        Local receive order reflects the polling schedule and network path as well
        as the source. Every output is explicitly tagged as unconfirmed until a
        synchronized event stream/replay establishes event-time ordering.
        """
        by_symbol: dict[str, list[VenueSnapshot]] = {}
        for snap in current:
            if snap.observation_status not in {"usable_for_descriptive_analysis_only", "usable"}:
                continue
            by_symbol.setdefault(snap.symbol, []).append(snap)

        observations: list[LeadLagObservation] = []
        min_move_pct = 0.0005
        for symbol, snaps in by_symbol.items():
            movers: list[tuple[VenueSnapshot, float]] = []
            for snap in snaps:
                prev = self.previous.get((snap.exchange, symbol))
                if not prev or prev.price <= 0 or not self._previous_is_fresh(snap, prev):
                    continue
                ret = (snap.price - prev.price) / prev.price
                if abs(ret) >= min_move_pct:
                    movers.append((snap, ret))
            movers.sort(
                key=lambda item: (
                    item[0].local_monotonic_ns
                    if item[0].local_monotonic_ns is not None
                    else item[0].local_ts_ms * 1_000_000
                )
            )
            for index, (leader, leader_ret) in enumerate(movers):
                for follower, follower_ret in movers[index + 1 :]:
                    if leader.exchange == follower.exchange or leader_ret * follower_ret <= 0:
                        continue
                    if leader.local_monotonic_ns is not None and follower.local_monotonic_ns is not None:
                        lag = (follower.local_monotonic_ns - leader.local_monotonic_ns) // 1_000_000
                    else:
                        lag = follower.local_ts_ms - leader.local_ts_ms
                    if lag < 0:
                        continue
                    observations.append(
                        LeadLagObservation(
                            symbol=symbol,
                            leader=leader.exchange,
                            follower=follower.exchange,
                            leader_return_pct=round(leader_ret * 100, 6),
                            follower_return_pct=round(follower_ret * 100, 6),
                            leader_local_ts_ms=leader.local_ts_ms,
                            follower_local_ts_ms=follower.local_ts_ms,
                            lag_ms=lag,
                            direction="UP" if leader_ret > 0 else "DOWN",
                            evidence_status="polling_order_unconfirmed",
                        )
                    )
        return observations

    def pressure(self, snapshots: list[VenueSnapshot] | None = None) -> dict[str, float]:
        """Return the latest descriptive pressure score, never an order signal."""
        if snapshots is None:
            return dict(self.last_pressure)
        return self._pressure_from_previous(snapshots)

    def _persist(self, snapshots: list[VenueSnapshot], leads: list[LeadLagObservation]) -> None:
        path = self.data_dir / "observations.jsonl"
        backup = path.with_suffix(path.suffix + ".1")
        row = {
            "local_ts_ms": time.time_ns() // 1_000_000,
            "snapshots": [
                {key: value for key, value in asdict(x).items() if key != "local_monotonic_ns"}
                for x in snapshots
            ],
            "lead_lag": [asdict(x) for x in leads],
            "pressure": dict(self.last_pressure),
            "quality_rejections_total": self.quality_rejections,
            "lead_lag_semantics": "candidate_only_polling_receive_order_unconfirmed",
        }
        encoded = json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n"
        max_bytes = getattr(self, "max_persist_bytes", 64 * 1024 * 1024)
        if not append_bounded_jsonl(path, backup, encoded, max_bytes):
            raise OSError("radar_observation_record_exceeds_storage_limit")

    def collection_metrics(self) -> dict[str, Any]:
        """Operational public-data counters; excludes private account data."""
        return {
            "request_attempts": self.request_attempts,
            "successful_observations": self.successful_observations,
            "request_errors": self.request_errors,
            "metadata_loads": self.metadata_loads,
            "metadata_errors": self.metadata_errors,
            "quality_rejections": self.quality_rejections,
            "stale_observations": getattr(self, "stale_observations", 0),
            "source_progress_ahead_observations": getattr(self, "source_progress_ahead_observations", 0),
            "max_temporal_gap_ms": getattr(self, "max_temporal_gap_ms", 300_000),
            "max_source_progress_skew_ms": getattr(self, "max_source_progress_skew_ms", 60_000),
            "observation_only_recovery_samples": getattr(self, "observation_only_recovery_samples", 3),
            "observation_only_rebaselines": getattr(self, "observation_only_rebaselines", 0),
            "persistence_batches": self.persistence_batches,
            "persistence_errors": self.persistence_errors,
            "last_observation_ms": self.last_observation_ms,
            "configured_venues": list(self.exchanges),
            "venues": {name: dict(metrics) for name, metrics in sorted(self.per_venue_metrics.items())},
            "data_source": "public_market_data",
            "private_account_access": False,
            "order_authority": False,
        }

    def close(self) -> None:
        locks = getattr(self, "client_locks", {})
        for name, client in self.clients.items():
            try:
                client_lock = locks.get(name) if isinstance(locks, dict) else None
                if client_lock is None:
                    client.close()
                else:
                    # Connector API reads share this lock with the collector.
                    # Close must wait for an in-flight bounded public read to finish.
                    with client_lock:
                        client.close()
            except Exception:
                pass
