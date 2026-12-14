from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Iterable, List, Mapping, Sequence

from PC_ENGINE.core.exchange_rules import ExchangeRulesEngine
from PC_ENGINE.exchanges.ccxt_client import redact_transport_secrets


@dataclass
class PreflightResult:
    ok: bool
    errors: List[str]
    warnings: List[str]
    venue_health: dict[str, dict] = field(default_factory=dict)


@dataclass
class MarketDataQualityResult:
    ok: bool
    errors: List[str]
    warnings: List[str]
    valid_rows: int


def validate_market_candles(
    candles: Iterable[Mapping[str, object]],
    *,
    max_gap_seconds: float | None = None,
    max_age_seconds: float | None = None,
    now_seconds: float | None = None,
) -> MarketDataQualityResult:
    """Fail-closed validation for OHLCV candles before strategy consumption."""
    errors: List[str] = []
    warnings: List[str] = []
    rows = list(candles)

    if not rows:
        return MarketDataQualityResult(False, ["no market data rows"], [], 0)

    previous_timestamp: float | None = None
    latest_timestamp: float | None = None
    seen_timestamps: set[float] = set()
    valid_rows = 0

    for index, row in enumerate(rows):
        prefix = f"row {index}"
        required = ("timestamp", "open", "high", "low", "close", "volume")
        missing = [field for field in required if field not in row]
        if missing:
            errors.append(f"{prefix}: missing fields: {','.join(missing)}")
            continue

        try:
            timestamp = float(row["timestamp"])
            open_price = float(row["open"])
            high_price = float(row["high"])
            low_price = float(row["low"])
            close_price = float(row["close"])
            volume = float(row["volume"])
        except (TypeError, ValueError):
            errors.append(f"{prefix}: non-numeric market data")
            continue

        if not all(math.isfinite(value) for value in (
            timestamp, open_price, high_price, low_price, close_price, volume
        )):
            errors.append(f"{prefix}: non-finite market data")
            continue

        normalized_timestamp = timestamp / 1000.0 if abs(timestamp) >= 1e11 else timestamp
        if normalized_timestamp in seen_timestamps:
            errors.append(f"{prefix}: duplicate timestamp")
            continue
        seen_timestamps.add(normalized_timestamp)

        if previous_timestamp is not None:
            delta = normalized_timestamp - previous_timestamp
            if delta <= 0:
                errors.append(f"{prefix}: non-increasing timestamp")
                continue
            if max_gap_seconds is not None and delta > max_gap_seconds:
                errors.append(
                    f"{prefix}: timestamp gap {delta:g}s exceeds {max_gap_seconds:g}s"
                )
        previous_timestamp = normalized_timestamp
        latest_timestamp = normalized_timestamp

        if min(open_price, high_price, low_price, close_price) <= 0:
            errors.append(f"{prefix}: non-positive OHLC price")
            continue
        if high_price < max(open_price, close_price, low_price):
            errors.append(f"{prefix}: impossible high price")
            continue
        if low_price > min(open_price, close_price, high_price):
            errors.append(f"{prefix}: impossible low price")
            continue
        if volume < 0:
            errors.append(f"{prefix}: negative volume")
            continue

        valid_rows += 1

    if latest_timestamp is not None and max_age_seconds is not None:
        reference_now = float(now_seconds) if now_seconds is not None else time.time()
        if not math.isfinite(reference_now) or max_age_seconds < 0:
            errors.append("market data freshness configuration invalid")
        else:
            age = reference_now - latest_timestamp
            if age < -5.0:
                errors.append(f"latest timestamp is in the future by {-age:g}s")
            elif age > max_age_seconds:
                errors.append(
                    f"latest market data age {age:g}s exceeds {max_age_seconds:g}s"
                )

    return MarketDataQualityResult(
        ok=not errors,
        errors=errors,
        warnings=warnings,
        valid_rows=valid_rows,
    )


def validate_ohlcv_rows(
    candles: Sequence[Sequence[object]],
    *,
    max_gap_seconds: float | None = None,
    max_age_seconds: float | None = None,
    now_seconds: float | None = None,
) -> MarketDataQualityResult:
    """Validate CCXT-style [timestamp, open, high, low, close, volume] rows.

    Malformed rows are rejected before any downstream consumer sees them.
    """
    mapped: list[Mapping[str, object]] = []
    errors: list[str] = []
    for index, row in enumerate(candles):
        if len(row) != 6:
            errors.append(f"row {index}: expected 6 OHLCV fields, got {len(row)}")
            continue
        mapped.append({
            "timestamp": row[0],
            "open": row[1],
            "high": row[2],
            "low": row[3],
            "close": row[4],
            "volume": row[5],
        })

    result = validate_market_candles(
        mapped,
        max_gap_seconds=max_gap_seconds,
        max_age_seconds=max_age_seconds,
        now_seconds=now_seconds,
    )
    if errors:
        # Any malformed CCXT row makes the batch fail-closed. Keep the
        # downstream diagnostics from the remaining rows, but do not report
        # a partially valid batch as consumable market data.
        return MarketDataQualityResult(
            ok=False,
            errors=errors + result.errors,
            warnings=result.warnings,
            valid_rows=0,
        )
    return result


class PreflightChecker:
    def __init__(self, config: dict, rules: ExchangeRulesEngine):
        self.config = config
        self.rules = rules

    def run(self, exchanges: dict) -> PreflightResult:
        errors: List[str] = []
        warnings: List[str] = []
        venue_health: dict[str, dict] = {}

        if not exchanges:
            errors.append("no exchange enabled")

        mode = str(self.config.get("mode", "PAPER")).upper()
        if mode == "REAL":
            warnings.append("REAL mode configured: confirm manually before start")

        symbols = self.config.get("symbols", [])
        if not symbols:
            errors.append("no symbols configured")

        usable_venues: list[str] = []
        for name, exchange in exchanges.items():
            venue_errors: list[str] = []
            try:
                exchange.fetch_balance()
            except Exception as exc:
                message = f"balance check failed: {type(exc).__name__}: {redact_transport_secrets(exc)}"
                if mode == "REAL":
                    venue_errors.append(message)
                else:
                    warnings.append(f"{name}: balance check unavailable in paper/public mode: {exc}")

            checked_symbols = 0
            for symbol in symbols:
                try:
                    ticker = exchange.fetch_ticker(symbol)
                    price = float(ticker.get("last") or 0)
                    if price <= 0:
                        raise ValueError("invalid ticker price")
                    self.rules.load_symbol_rules(exchange, symbol)
                    checked_symbols += 1
                except Exception as exc:
                    venue_errors.append(f"{symbol}: market/rules check failed: {type(exc).__name__}: {redact_transport_secrets(exc)}")

            usable = bool(symbols) and checked_symbols == len(symbols) and not venue_errors
            venue_health[name] = {
                "usable": usable,
                "symbols_checked": checked_symbols,
                "symbols_required": len(symbols),
                "errors": list(venue_errors),
            }
            if usable:
                usable_venues.append(name)
            elif mode == "REAL":
                errors.extend(f"{name}: {detail}" for detail in venue_errors)
            else:
                warnings.extend(f"{name}: {detail}" for detail in venue_errors)

        if mode == "PAPER" and exchanges and symbols and not usable_venues:
            errors.append("no configured exchange passed public market-data preflight")
        if mode == "REAL" and exchanges and not usable_venues:
            errors.append("no configured exchange passed required REAL preflight")

        return PreflightResult(ok=not errors, errors=errors, warnings=warnings, venue_health=venue_health)
