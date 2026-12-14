from __future__ import annotations

import tempfile
import unittest
from unittest.mock import patch

from PC_ENGINE.radar.market_radar import LeadLagObservation, MarketRadar, VenueSnapshot


class MarketRadarTests(unittest.TestCase):
    def test_detects_candidate_lead_lag_but_marks_polling_order_unconfirmed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            radar = MarketRadar.__new__(MarketRadar)
            radar.previous = {
                ("binance", "BTC/USDT"): VenueSnapshot("binance", "BTC/USDT", 100.0, 99.9, 100.1, 1000, 1000, 1100, None),
                ("okx", "BTC/USDT"): VenueSnapshot("okx", "BTC/USDT", 100.0, 99.9, 100.1, 1000, 1000, 1100, None),
            }
            current = [
                VenueSnapshot("okx", "BTC/USDT", 100.08, 100.0, 100.1, 1100, 2000, 2000, None),
                VenueSnapshot("binance", "BTC/USDT", 100.07, 100.0, 100.1, 1100, 2001, 2001, None),
            ]
            events = radar._detect_leads(current)
            self.assertEqual(len(events), 1)
            self.assertIsInstance(events[0], LeadLagObservation)
            self.assertEqual(events[0].leader, "okx")
            self.assertEqual(events[0].follower, "binance")
            self.assertEqual(events[0].direction, "UP")
            self.assertEqual(events[0].lag_ms, 1)
            self.assertEqual(events[0].evidence_status, "polling_order_unconfirmed")

    def test_pressure_is_normalized(self) -> None:
        radar = MarketRadar.__new__(MarketRadar)
        radar.previous = {
            ("binance", "BTC/USDT"): VenueSnapshot(
                "binance", "BTC/USDT", 100.0, 0, 0, 0, 1000, 0, None,
                local_monotonic_ns=1_000_000_000,
            ),
        }
        snapshots = [VenueSnapshot(
            "binance", "BTC/USDT", 100.1, 0, 0, 0, 1001, 1, None,
            local_monotonic_ns=2_000_000_000,
        )]
        pressure = radar._pressure_from_previous(snapshots)
        self.assertGreater(pressure["BTC/USDT"], 0)
        self.assertLessEqual(pressure["BTC/USDT"], 1)

    def test_exchange_clock_difference_is_never_reported_as_latency(self) -> None:
        class Client:
            def fetch_ticker(self, _symbol):
                return {
                    "last": 100.0, "bid": 99.9, "ask": 100.1,
                    "baseVolume": 12.0, "timestamp": 1_700_000_000_000,
                }

        radar = MarketRadar.__new__(MarketRadar)
        radar.clients = {"binance": Client()}
        radar.symbols = ["BTC/USDT"]
        radar.previous = {}
        radar.last_pressure = {}
        radar.quality_rejections = 0
        radar._persist = lambda _snapshots, _leads: None
        with patch("PC_ENGINE.radar.market_radar.time.monotonic_ns", side_effect=[10_000_000, 13_500_000]), \
             patch("PC_ENGINE.radar.market_radar.time.time_ns", return_value=1_700_000_000_000_000_000):
            snapshots, leads = radar.snapshot()

        self.assertEqual(len(snapshots), 1)
        self.assertEqual(leads, [])
        self.assertIsNone(snapshots[0].latency_ms)
        self.assertEqual(snapshots[0].request_duration_ms, 3.5)
        self.assertEqual(
            snapshots[0].timing_quality,
            "source_timestamp_present_polling_order_unconfirmed",
        )
        self.assertEqual(snapshots[0].observation_status, "usable_for_descriptive_analysis_only")

    def test_duplicate_or_out_of_order_exchange_timestamp_is_rejected(self) -> None:
        class Client:
            def fetch_ticker(self, _symbol):
                return {
                    "last": 100.0, "bid": 99.9, "ask": 100.1,
                    "baseVolume": 12.0, "timestamp": 1_700_000_000_000,
                }

        radar = MarketRadar.__new__(MarketRadar)
        radar.clients = {"binance": Client()}
        radar.symbols = ["BTC/USDT"]
        radar.previous = {
            ("binance", "BTC/USDT"): VenueSnapshot(
                "binance", "BTC/USDT", 99.0, 98.9, 99.1, 12.0,
                1_700_000_000_000, 1_800_000_000_000, None,
            )
        }
        radar.last_pressure = {}
        radar.quality_rejections = 0
        radar._persist = lambda _snapshots, _leads: None
        with patch("PC_ENGINE.radar.market_radar.time.monotonic_ns", side_effect=[10, 20]), \
             patch("PC_ENGINE.radar.market_radar.time.time_ns", return_value=1_800_000_000_100_000_000):
            snapshots, leads = radar.snapshot()

        self.assertEqual(snapshots, [])
        self.assertEqual(leads, [])
        self.assertEqual(radar.quality_rejections, 1)
        self.assertEqual(radar.previous[("binance", "BTC/USDT")].price, 99.0)

    def test_malformed_exchange_timestamp_is_rejected_without_crashing(self) -> None:
        self.assertFalse(
            MarketRadar._validate_ticker_snapshot(
                price=100, bid=99.9, ask=100.1, volume=1, exchange_ts_ms=float("inf")
            )
        )
        self.assertFalse(
            MarketRadar._validate_ticker_snapshot(
                price=100, bid=99.9, ask=100.1, volume=1, exchange_ts_ms=float("nan")
            )
        )



    def test_boolean_exchange_timestamp_is_rejected(self) -> None:
        class Client:
            def fetch_ticker(self, _symbol):
                return {
                    "last": 100.0,
                    "bid": 99.9,
                    "ask": 100.1,
                    "baseVolume": 12.0,
                    "timestamp": True,
                }

        radar = MarketRadar.__new__(MarketRadar)
        radar.clients = {"binance": Client()}
        radar.symbols = ["BTC/USDT"]
        radar.previous = {}
        radar.last_pressure = {}
        radar.quality_rejections = 0
        radar._persist = lambda _snapshots, _leads: None

        snapshots, leads = radar.snapshot()

        self.assertEqual(snapshots, [])
        self.assertEqual(leads, [])
        self.assertEqual(radar.quality_rejections, 1)

    def test_ccxt_clients_receive_clamped_request_timeout(self) -> None:
        captured = {}
        load_markets_calls = []

        class Client:
            def __init__(self, options):
                self.options = options

            def load_markets(self):
                load_markets_calls.append(True)
                return {}

        def factory(options):
            captured.update(options)
            return Client(options)

        with tempfile.TemporaryDirectory() as tmp, patch("PC_ENGINE.radar.market_radar.ccxt.binance", factory):
            MarketRadar(
                exchanges=["binance"],
                symbols=[],
                data_dir=tmp,
                request_timeout_ms=999999,
            )

        self.assertEqual(captured["timeout"], 60000)
        self.assertTrue(captured["enableRateLimit"])
        self.assertEqual(load_markets_calls, [], "market metadata must not load synchronously during construction")
    def test_snapshot_uses_shared_client_lock(self) -> None:
        class RecordingLock:
            def __init__(self):
                self.entered = False

            def __enter__(self):
                self.entered = True
                return self

            def __exit__(self, *_args):
                return False

        class Client:
            def fetch_ticker(self, _symbol):
                return {
                    "last": 100.0, "bid": 99.9, "ask": 100.1,
                    "baseVolume": 12.0, "timestamp": 1_700_000_000_000,
                }

        radar = MarketRadar.__new__(MarketRadar)
        lock = RecordingLock()
        radar.clients = {"binance": Client()}
        radar.client_locks = {"binance": lock}
        radar.symbols = ["BTC/USDT"]
        radar.previous = {}
        radar.last_pressure = {}
        radar.quality_rejections = 0
        radar.request_attempts = 0
        radar.successful_observations = 0
        radar.request_errors = 0
        radar.persistence_batches = 0
        radar.persistence_errors = 0
        radar.last_observation_ms = None
        radar.per_venue_metrics = {}
        radar._persist = lambda _snapshots, _leads: None

        radar.snapshot()

        self.assertTrue(lock.entered)

    def test_snapshot_stops_before_starting_another_request(self) -> None:
        import threading

        class Client:
            def __init__(self):
                self.calls = 0

            def fetch_ticker(self, _symbol):
                self.calls += 1
                raise AssertionError("cancelled radar must not start a request")

        event = threading.Event()
        event.set()
        client = Client()
        radar = MarketRadar.__new__(MarketRadar)
        radar.clients = {"binance": client}
        radar.symbols = ["BTC/USDT"]
        radar.previous = {}
        radar.last_pressure = {}
        radar.quality_rejections = 0
        radar.stop_event = event
        radar._persist = lambda _snapshots, _leads: None

        snapshots, leads = radar.snapshot()

        self.assertEqual(snapshots, [])
        self.assertEqual(leads, [])
        self.assertEqual(client.calls, 0)


    def test_collection_metrics_separate_success_quality_rejection_and_request_error(self):
        class Client:
            def __init__(self):
                self.results = iter([
                    {"last": 100.0, "bid": 99.9, "ask": 100.1, "baseVolume": 12.0, "timestamp": 1700000000000},
                    {"last": 0.0, "bid": 0.0, "ask": 0.0, "baseVolume": 0.0, "timestamp": 1700000001000},
                    RuntimeError("venue unavailable"),
                ])

            def fetch_ticker(self, _symbol):
                result = next(self.results)
                if isinstance(result, Exception):
                    raise result
                return result

        radar = MarketRadar.__new__(MarketRadar)
        radar.clients = {"binance": Client()}
        radar.exchanges = ["binance"]
        radar.symbols = ["BTC/USDT", "ETH/USDT", "SOL/USDT"]
        radar.previous = {}
        radar.last_pressure = {}
        radar.quality_rejections = 0
        radar.request_attempts = 0
        radar.successful_observations = 0
        radar.request_errors = 0
        radar.persistence_batches = 0
        radar.persistence_errors = 0
        radar.last_observation_ms = None
        radar.per_venue_metrics = {
            "binance": {"attempts": 0, "successes": 0, "errors": 0, "quality_rejections": 0}
        }
        persisted = []
        radar._persist = lambda snapshots, leads: persisted.append((snapshots, leads))

        snapshots, _ = radar.snapshot()
        metrics = radar.collection_metrics()

        self.assertEqual(len(snapshots), 1)
        self.assertEqual(metrics["request_attempts"], 3)
        self.assertEqual(metrics["successful_observations"], 1)
        self.assertEqual(metrics["request_errors"], 1)
        self.assertEqual(metrics["quality_rejections"], 1)
        self.assertEqual(metrics["persistence_batches"], 1)
        self.assertEqual(metrics["persistence_errors"], 0)
        self.assertEqual(metrics["venues"]["binance"]["successes"], 1)
        self.assertFalse(metrics["private_account_access"])
        self.assertFalse(metrics["order_authority"])
        self.assertEqual(len(persisted), 1)

    def test_collection_metrics_count_persistence_failure(self):
        radar = MarketRadar.__new__(MarketRadar)
        radar.clients = {}
        radar.exchanges = []
        radar.symbols = []
        radar.previous = {}
        radar.last_pressure = {}
        radar.quality_rejections = 0
        radar.request_attempts = 0
        radar.successful_observations = 0
        radar.request_errors = 0
        radar.persistence_batches = 0
        radar.persistence_errors = 0
        radar.last_observation_ms = None
        radar.per_venue_metrics = {}

        def fail_persist(_snapshots, _leads):
            raise OSError("disk unavailable")

        radar._persist = fail_persist
        with self.assertRaises(OSError):
            radar.snapshot()
        self.assertEqual(radar.collection_metrics()["persistence_errors"], 1)


    def test_observation_persistence_rotates_within_configured_disk_cap(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            radar = MarketRadar.__new__(MarketRadar)
            radar.data_dir = Path(tmp)
            radar.last_pressure = {}
            radar.quality_rejections = 0
            radar.max_persist_bytes = 512
            for _ in range(20):
                radar._persist([], [])
            output = Path(tmp) / "observations.jsonl"
            backup = Path(tmp) / "observations.jsonl.1"
            self.assertLessEqual(output.stat().st_size, 512)
            self.assertLessEqual(backup.stat().st_size, 512)
            self.assertGreater(output.stat().st_size, 0)
            self.assertGreater(backup.stat().st_size, 0)




def test_snapshot_rebaselines_after_gap_without_derived_pressure_or_leads():
    class Client:
        def __init__(self, price):
            self.price = price

        def fetch_ticker(self, _symbol):
            return {
                "last": self.price, "bid": self.price - 0.1, "ask": self.price + 0.1,
                "baseVolume": 12.0, "timestamp": 1_699_999_600_000,
            }

    radar = MarketRadar.__new__(MarketRadar)
    radar.clients = {"binance": Client(101.0), "okx": Client(101.0)}
    radar.exchanges = ["binance", "okx"]
    radar.symbols = ["BTC/USDT"]
    radar.previous = {
        (venue, "BTC/USDT"): VenueSnapshot(
            venue, "BTC/USDT", 100.0, 99.9, 100.1, 12.0,
            1_699_999_000_000, 1_699_999_000_000, None,
            local_monotonic_ns=1_000_000_000,
        )
        for venue in ("binance", "okx")
    }
    radar.last_pressure = {}
    radar.quality_rejections = 0
    radar._persist = lambda _snapshots, _leads: None

    with patch("PC_ENGINE.radar.market_radar.time.monotonic_ns", side_effect=[600_000_000_000, 601_000_000_000, 602_000_000_000, 603_000_000_000]), \
         patch("PC_ENGINE.radar.market_radar.time.time_ns", return_value=1_700_000_000_000_000_000):
        snapshots, leads = radar.snapshot()

    assert len(snapshots) == 2
    assert radar.last_pressure == {}
    assert leads == []
    assert all(
        radar.previous[(venue, "BTC/USDT")].exchange_ts_ms == 1_699_999_600_000
        for venue in ("binance", "okx")
    )


if __name__ == "__main__":
    unittest.main()


def test_close_waits_for_shared_client_lock():
    class RecordingLock:
        entered = False

        def __enter__(self):
            self.entered = True
            return self

        def __exit__(self, *_args):
            return False

    class Client:
        closed_under_lock = False

        def close(self):
            self.closed_under_lock = lock.entered

    lock = RecordingLock()
    client = Client()
    radar = MarketRadar.__new__(MarketRadar)
    radar.clients = {"binance": client}
    radar.client_locks = {"binance": lock}

    radar.close()

    assert client.closed_under_lock is True


def test_snapshot_loads_ccxt_metadata_once_before_ticker_requests():
    class Client:
        def __init__(self):
            self.markets = None
            self.metadata_calls = 0
            self.ticker_calls = 0

        def load_markets(self):
            self.metadata_calls += 1
            self.markets = {"BTC/USDT": {}}
            return self.markets

        def fetch_ticker(self, symbol):
            self.ticker_calls += 1
            return {"last": 100.0, "bid": 99.9, "ask": 100.1, "baseVolume": 12.0, "timestamp": 1700000000000}

    client = Client()
    radar = MarketRadar.__new__(MarketRadar)
    radar.clients = {"binance": client}
    radar.client_locks = {}
    radar.exchanges = ["binance"]
    radar.symbols = ["BTC/USDT", "ETH/USDT"]
    radar.previous = {}
    radar.last_pressure = {}
    radar.quality_rejections = 0
    radar.request_attempts = 0
    radar.successful_observations = 0
    radar.request_errors = 0
    radar.persistence_batches = 0
    radar.persistence_errors = 0
    radar.last_observation_ms = None
    radar.per_venue_metrics = {}
    radar._persist = lambda _snapshots, _leads: None

    snapshots, _ = radar.snapshot()

    assert len(snapshots) == 2
    assert client.metadata_calls == 1
    assert client.ticker_calls == 2
    assert radar.collection_metrics()["metadata_loads"] == 1
    assert radar.collection_metrics()["metadata_errors"] == 0


def test_snapshot_observes_stop_after_metadata_before_starting_ticker():
    import threading

    stopped = threading.Event()

    class Client:
        def __init__(self):
            self.metadata_calls = 0
            self.ticker_calls = 0

        def load_markets(self):
            self.metadata_calls += 1
            stopped.set()
            return {"BTC/USDT": {}}

        def fetch_ticker(self, _symbol):
            self.ticker_calls += 1
            raise AssertionError("ticker request must not start after cancellation")

    client = Client()
    radar = MarketRadar.__new__(MarketRadar)
    radar.clients = {"binance": client}
    radar.client_locks = {}
    radar.exchanges = ["binance"]
    radar.symbols = ["BTC/USDT"]
    radar.previous = {}
    radar.last_pressure = {}
    radar.quality_rejections = 0
    radar.request_attempts = 0
    radar.successful_observations = 0
    radar.request_errors = 0
    radar.persistence_batches = 0
    radar.persistence_errors = 0
    radar.last_observation_ms = None
    radar.per_venue_metrics = {}
    radar.stop_event = stopped
    radar._persist = lambda _snapshots, _leads: None

    snapshots, leads = radar.snapshot()

    assert snapshots == []
    assert leads == []
    assert client.metadata_calls == 1
    assert client.ticker_calls == 0
    assert radar.collection_metrics()["metadata_loads"] == 1


def test_snapshot_does_not_cache_metadata_when_cancelled_while_waiting_for_client_lock():
    import threading

    stopped = threading.Event()

    class CancellingLock:
        def __enter__(self):
            stopped.set()
            return self

        def __exit__(self, *_args):
            return False

    class Client:
        def __init__(self):
            self.metadata_calls = 0
            self.ticker_calls = 0

        def load_markets(self):
            self.metadata_calls += 1

        def fetch_ticker(self, _symbol):
            self.ticker_calls += 1
            raise AssertionError("no ticker request after cancellation")

    client = Client()
    radar = MarketRadar.__new__(MarketRadar)
    radar.clients = {"binance": client}
    radar.client_locks = {"binance": CancellingLock()}
    radar.exchanges = ["binance"]
    radar.symbols = ["BTC/USDT"]
    radar.previous = {}
    radar.last_pressure = {}
    radar.quality_rejections = 0
    radar.request_attempts = 0
    radar.successful_observations = 0
    radar.request_errors = 0
    radar.persistence_batches = 0
    radar.persistence_errors = 0
    radar.last_observation_ms = None
    radar.per_venue_metrics = {}
    radar.stop_event = stopped
    radar._persist = lambda _snapshots, _leads: None

    snapshots, _ = radar.snapshot()

    assert snapshots == []
    assert client.metadata_calls == 0
    assert client.ticker_calls == 0
    assert "binance" not in radar.metadata_loaded_venues
    assert radar.collection_metrics()["metadata_loads"] == 0



def test_snapshot_marks_stale_source_progress_observation_only():
    class Client:
        def fetch_ticker(self, _symbol):
            return {
                "last": 101.0, "bid": 100.9, "ask": 101.1,
                "baseVolume": 12.0, "timestamp": 1_699_999_100_000,
            }

    radar = MarketRadar.__new__(MarketRadar)
    radar.clients = {"binance": Client()}
    radar.exchanges = ["binance"]
    radar.symbols = ["BTC/USDT"]
    radar.previous = {
        ("binance", "BTC/USDT"): VenueSnapshot(
            "binance", "BTC/USDT", 100.0, 99.9, 100.1, 12.0,
            1_699_999_000_000, 1_699_999_000_000, None,
            local_monotonic_ns=1_000_000_000,
        )
    }
    radar.last_pressure = {}
    radar.quality_rejections = 0
    radar.stale_observations = 0
    radar.source_progress_ahead_observations = 0
    radar._persist = lambda _snapshots, _leads: None

    with patch("PC_ENGINE.radar.market_radar.time.monotonic_ns", side_effect=[600_000_000_000, 601_000_000_000]), \
         patch("PC_ENGINE.radar.market_radar.time.time_ns", return_value=1_700_000_000_000_000_000):
        snapshots, leads = radar.snapshot()

    assert len(snapshots) == 1
    assert snapshots[0].observation_status == "stale_source_timestamp_progress_observation_only"
    assert leads == []
    assert radar.last_pressure == {}
    assert radar.previous[("binance", "BTC/USDT")].price == 100.0
    assert radar.collection_metrics()["stale_observations"] == 1


def test_snapshot_marks_excessive_source_progress_ahead_observation_only():
    class Client:
        def fetch_ticker(self, _symbol):
            return {
                "last": 101.0, "bid": 100.9, "ask": 101.1,
                "baseVolume": 12.0, "timestamp": 1_700_000_100_000,
            }

    radar = MarketRadar.__new__(MarketRadar)
    radar.clients = {"binance": Client()}
    radar.exchanges = ["binance"]
    radar.symbols = ["BTC/USDT"]
    radar.previous = {
        ("binance", "BTC/USDT"): VenueSnapshot(
            "binance", "BTC/USDT", 100.0, 99.9, 100.1, 12.0,
            1_700_000_000_000, 1_699_999_000_000, None,
            local_monotonic_ns=1_000_000_000,
        )
    }
    radar.last_pressure = {}
    radar.quality_rejections = 0
    radar.stale_observations = 0
    radar.source_progress_ahead_observations = 0
    radar._persist = lambda _snapshots, _leads: None

    with patch("PC_ENGINE.radar.market_radar.time.monotonic_ns", side_effect=[1_999_000_000, 2_000_000_000]), \
         patch("PC_ENGINE.radar.market_radar.time.time_ns", return_value=1_700_000_100_000_000_000):
        snapshots, leads = radar.snapshot()

    assert len(snapshots) == 1
    assert snapshots[0].observation_status == "source_timestamp_progress_ahead_observation_only"
    assert leads == []
    assert radar.last_pressure == {}
    assert radar.previous[("binance", "BTC/USDT")].price == 100.0
    assert radar.collection_metrics()["source_progress_ahead_observations"] == 1


def test_snapshot_rejects_fractional_exchange_timestamp_instead_of_truncating():
    class Client:
        def fetch_ticker(self, _symbol):
            return {
                "last": 101.0, "bid": 100.9, "ask": 101.1,
                "baseVolume": 12.0, "timestamp": 1_700_000_000_000.5,
            }

    radar = MarketRadar.__new__(MarketRadar)
    radar.clients = {"binance": Client()}
    radar.symbols = ["BTC/USDT"]
    radar.previous = {}
    radar.last_pressure = {}
    radar.quality_rejections = 0
    radar._persist = lambda _snapshots, _leads: None

    snapshots, leads = radar.snapshot()

    assert snapshots == []
    assert leads == []
    assert radar.quality_rejections == 1


def test_observation_only_venue_rebaselines_after_three_consistent_cycles():
    class Client:
        def __init__(self):
            self.timestamps = iter([2_000_000, 2_001_000, 2_002_000, 2_003_000])
            self.prices = iter([100.0, 101.0, 102.0, 103.0])

        def fetch_ticker(self, _symbol):
            price = next(self.prices)
            return {
                "last": price, "bid": price - 0.1, "ask": price + 0.1,
                "baseVolume": 10.0, "timestamp": next(self.timestamps),
            }

    radar = MarketRadar.__new__(MarketRadar)
    radar.clients = {"binance": Client()}
    radar.exchanges = ["binance"]
    radar.symbols = ["BTC/USDT"]
    radar.metadata_loaded_venues = {"binance"}
    radar.per_venue_metrics = {"binance": {}}
    radar.previous = {
        ("binance", "BTC/USDT"): VenueSnapshot(
            "binance", "BTC/USDT", 99.0, 98.9, 99.1, 10.0,
            1_000_000, 1_000, None, local_monotonic_ns=1_000_000_000,
        )
    }
    radar.last_pressure = {}
    radar.quality_rejections = 0
    radar.observation_only_progress = {}
    radar.observation_only_recovery_samples = 3
    radar.observation_only_rebaselines = 0
    radar.max_temporal_gap_ms = 300_000
    radar.max_source_progress_skew_ms = 60_000
    radar._persist = lambda _snapshots, _leads: None

    monotonic_values = [
        1_999_000_000, 2_000_000_000,
        2_999_000_000, 3_000_000_000,
        3_999_000_000, 4_000_000_000,
        4_999_000_000, 5_000_000_000,
    ]
    with patch("PC_ENGINE.radar.market_radar.time.monotonic_ns", side_effect=monotonic_values), \
         patch("PC_ENGINE.radar.market_radar.time.time_ns", return_value=1_700_000_000_000_000_000):
        first, _ = radar.snapshot()
        second, _ = radar.snapshot()
        third, _ = radar.snapshot()
        rebaseline_timestamp = radar.previous[("binance", "BTC/USDT")].exchange_ts_ms
        rebaseline_pressure = dict(radar.last_pressure)
        fourth, _ = radar.snapshot()

    assert first[0].observation_status == "source_timestamp_progress_ahead_observation_only"
    assert second[0].observation_status == "source_timestamp_progress_ahead_observation_only"
    assert third[0].observation_status == "source_timestamp_progress_ahead_observation_only"
    assert radar.observation_only_rebaselines == 1
    assert rebaseline_timestamp == 2_002_000
    assert rebaseline_pressure == {}  # Rebaseline cycle cannot derive a return.
    assert fourth[0].observation_status == "usable_for_descriptive_analysis_only"
    assert radar.last_pressure["BTC/USDT"] > 0.0


def test_numeric_string_exchange_timestamp_is_rejected():
    class Client:
        def fetch_ticker(self, _symbol):
            return {
                "last": 101.0, "bid": 100.9, "ask": 101.1,
                "baseVolume": 12.0, "timestamp": "1700000000000",
            }

    radar = MarketRadar.__new__(MarketRadar)
    radar.clients = {"binance": Client()}
    radar.symbols = ["BTC/USDT"]
    radar.previous = {}
    radar.last_pressure = {}
    radar.quality_rejections = 0
    radar._persist = lambda _snapshots, _leads: None

    snapshots, leads = radar.snapshot()

    assert snapshots == []
    assert leads == []
    assert radar.quality_rejections == 1
