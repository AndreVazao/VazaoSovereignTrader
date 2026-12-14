from __future__ import annotations

from pathlib import Path

from PC_ENGINE.core.strategy import Signal
from PC_ENGINE.services.paper_market_collector import PaperMarketCollector
from PC_ENGINE.radar.evidence_ledger import EvidenceLedger, EvidenceLedgerRecord, EvidencePlaneSummary


class FakeStrategy:
    def analyse(self, symbol, ohlcv, spread_pct=0.0):
        return Signal("BUY", "TREND_UP", 0.8, "test", 0.01, 0.02)


def _ohlcv(count: int = 40):
    rows = []
    price = 100.0
    for i in range(count):
        price += 0.2
        rows.append([i * 60_000, price - 0.1, price + 0.2, price - 0.2, price, 1000.0])
    return rows


def test_collector_records_market_state(tmp_path: Path):
    settings = {
        "interval_seconds": 5,
        "polling_exchanges": [],
        "data_dir": str(tmp_path),
        "candlestick": {"enabled": True, "min_confidence": 0.70},
        "confluence": {
            "enabled": True,
            "observational_only": True,
            "paper_only": True,
            "data_dir": str(tmp_path),
            "derivatives": {"enabled": False, "observational_only": True},
        },
    }

    collector = PaperMarketCollector(
        settings=settings,
        symbols=["BTC/USDT"],
        ohlcv_fetcher=lambda symbol, timeframe, limit: _ohlcv(),
        strategy=FakeStrategy(),
    )
    try:
        recorded = collector.collect_once()
        assert recorded == 1
        state_path = tmp_path / "market_states.jsonl"
        assert state_path.exists()
        assert '"symbol":"BTC/USDT"' in state_path.read_text(encoding="utf-8")
        assert collector.snapshot()["cycles"] == 1
    finally:
        collector.stop()



def test_collector_ignores_observation_only_radar_prices(tmp_path: Path):
    from types import SimpleNamespace

    settings = {
        "polling_exchanges": [],
        "data_dir": str(tmp_path),
        "confluence": {
            "data_dir": str(tmp_path),
            "derivatives": {"enabled": False, "observational_only": True},
        },
    }
    collector = PaperMarketCollector(
        settings=settings,
        symbols=["BTC/USDT"],
        ohlcv_fetcher=lambda symbol, timeframe, limit: _ohlcv(),
        strategy=FakeStrategy(),
    )
    captured = []
    collector.radar.snapshot = lambda stop_event=None: (
        [SimpleNamespace(
            symbol="BTC/USDT",
            price=999_999.0,
            observation_status="stale_source_timestamp_progress_observation_only",
        )],
        [],
    )
    collector.radar.last_pressure = {"BTC/USDT": 0.42}
    collector.confluence.evaluate_and_record = lambda **kwargs: (
        captured.append(kwargs) or SimpleNamespace(risk_authorized=False, recorded=True)
    )
    collector.state_store.snapshot = lambda _symbol: None

    try:
        assert collector.collect_once() == 1
        assert len(captured) == 1
        assert captured[0]["price"] == _ohlcv()[-1][4]
        assert captured[0]["price"] != 999_999.0
        assert captured[0]["radar_pressure"] == 0.42
    finally:
        collector.stop()

def test_collector_never_uses_order_interface(tmp_path: Path):
    settings = {
        "polling_exchanges": [],
        "data_dir": str(tmp_path),
        "confluence": {
            "data_dir": str(tmp_path),
            "derivatives": {"enabled": False, "observational_only": True},
        },
    }
    calls = []

    collector = PaperMarketCollector(
        settings=settings,
        symbols=["BTC/USDT"],
        ohlcv_fetcher=lambda symbol, timeframe, limit: _ohlcv(),
        strategy=FakeStrategy(),
    )
    try:
        collector.collect_once()
        assert calls == []
    finally:
        collector.stop()


def _evidence_record(ts: int, eligible: bool = True):
    plane = EvidencePlaneSummary(
        "durable", "PASS" if eligible else "FAIL", 30, 2, 2 if eligible else 1,
        5.0 if eligible else -1.0, 1.0 if eligible else -2.0,
        1.0 if eligible else -2.0, 1.0 if eligible else 0.0, 2,
    )
    return EvidenceLedger.with_digest(EvidenceLedgerRecord(
        created_at_ms=ts,
        candidate_id="cand", version="1", strategy="momentum",
        symbol="BTC/USDT", regime="BULL", horizon_ms=5000,
        eligible=eligible, reason="ok" if eligible else "failed",
        reason_codes=() if eligible else ("failed",),
        data_start_ms=max(1, ts - 10000), data_end_ms=ts,
        state_count=30, outcome_count=30,
        durable_outcome=plane, chronological_oos=plane,
        source_digest="0" * 64,
    ))


def test_collector_refreshes_and_persists_evidence_learning(tmp_path: Path):
    ledger = tmp_path / "evidence_ledger.jsonl"
    EvidenceLedger.append(ledger, _evidence_record(1000, True))
    EvidenceLedger.append(ledger, _evidence_record(2000, False))
    settings = {
        "polling_exchanges": [],
        "data_dir": str(tmp_path),
        "learning_interval_cycles": 1,
        "evidence": {
            "ledger_path": str(ledger),
            "learning_loop": {
                "enabled": True,
                "recent_records": 1,
                "degradation_threshold": 0.20,
                "snapshot_path": str(tmp_path / "learning_snapshot.json"),
            },
        },
        "confluence": {
            "data_dir": str(tmp_path),
            "derivatives": {"enabled": False, "observational_only": True},
        },
    }
    collector = PaperMarketCollector(
        settings=settings,
        symbols=["BTC/USDT"],
        ohlcv_fetcher=lambda symbol, timeframe, limit: _ohlcv(),
        strategy=FakeStrategy(),
    )
    try:
        collector.collect_once()
        snapshot = collector.snapshot()["evidence_learning"]
        assert snapshot["snapshot"]["degradation_detected"]
        assert snapshot["snapshot"]["actions"][0]["action"] == "INVESTIGATE"
        assert Path(snapshot["snapshot_path"]).exists()
    finally:
        collector.stop()


def test_collector_fails_closed_on_tampered_evidence_learning_ledger(tmp_path: Path):
    ledger = tmp_path / "evidence_ledger.jsonl"
    EvidenceLedger.append(ledger, _evidence_record(1000, True))
    raw = ledger.read_text(encoding="utf-8").replace('"eligible":true', '"eligible":false')
    ledger.write_text(raw, encoding="utf-8")
    settings = {
        "polling_exchanges": [],
        "data_dir": str(tmp_path),
        "learning_interval_cycles": 1,
        "evidence": {"ledger_path": str(ledger)},
        "confluence": {
            "data_dir": str(tmp_path),
            "derivatives": {"enabled": False, "observational_only": True},
        },
    }
    collector = PaperMarketCollector(
        settings=settings,
        symbols=["BTC/USDT"],
        ohlcv_fetcher=lambda symbol, timeframe, limit: _ohlcv(),
        strategy=FakeStrategy(),
    )
    try:
        collector.collect_once()
        state = collector.snapshot()["evidence_learning"]
        assert state["errors"] == 1
        assert state["snapshot"] is None
        assert not Path(state["snapshot_path"]).exists()
    finally:
        collector.stop()


def test_collector_blocks_stale_ohlcv_with_freshness_gate(tmp_path: Path):
    now_ms = 1_700_000_000_000
    stale_start_ms = now_ms - 300_000 - (39 * 60_000)
    stale_rows = [
        [stale_start_ms + i * 60_000, 100.0, 101.0, 99.0, 100.5, 1000.0]
        for i in range(40)
    ]
    settings = {
        "polling_exchanges": [],
        "data_dir": str(tmp_path),
        "market_data_quality": {
            "max_gap_seconds": 180,
            "max_age_seconds": 120,
        },
        "confluence": {
            "data_dir": str(tmp_path),
            "derivatives": {"enabled": False, "observational_only": True},
        },
    }

    collector = PaperMarketCollector(
        settings=settings,
        symbols=["BTC/USDT"],
        ohlcv_fetcher=lambda symbol, timeframe, limit: stale_rows,
        strategy=FakeStrategy(),
    )
    try:
        recorded = collector.collect_once()
        assert recorded == 0
        assert collector.snapshot()["errors"] >= 1
    finally:
        collector.stop()


def test_collector_retains_live_worker_after_shutdown_timeout(tmp_path: Path, monkeypatch):
    import threading

    entered = threading.Event()
    release = threading.Event()

    def blocked_fetcher(symbol, timeframe, limit):
        entered.set()
        release.wait(5)
        return _ohlcv()

    collector = PaperMarketCollector(
        settings={
            "interval_seconds": 2,
            "polling_exchanges": [],
            "data_dir": str(tmp_path),
            "confluence": {
                "data_dir": str(tmp_path),
                "derivatives": {"enabled": False, "observational_only": True},
            },
        },
        symbols=["BTC/USDT"],
        ohlcv_fetcher=blocked_fetcher,
        strategy=FakeStrategy(),
    )
    collector.start()
    assert entered.wait(1)
    worker = collector.thread
    assert worker is not None

    with monkeypatch.context() as patcher:
        patcher.setattr(threading.Thread, "join", lambda self, timeout=None: None)
        assert collector.stop() is False

    assert collector.thread is worker
    assert worker.is_alive()
    assert collector._radar_closed is False

    release.set()
    worker.join(timeout=1)
    assert not worker.is_alive()
    assert collector.stop() is True
    assert collector.thread is None
    assert collector._radar_closed is True


def test_collector_rebuilds_closed_radar_on_restart(tmp_path: Path):
    collector = PaperMarketCollector(
        settings={
            "polling_exchanges": [],
            "data_dir": str(tmp_path),
            "confluence": {
                "data_dir": str(tmp_path),
                "derivatives": {"enabled": False, "observational_only": True},
            },
        },
        symbols=["BTC/USDT"],
        ohlcv_fetcher=lambda symbol, timeframe, limit: _ohlcv(),
        strategy=FakeStrategy(),
    )
    original_radar = collector.radar
    assert collector.stop() is True
    assert collector._radar_closed is True

    collector.start()
    assert collector.radar is not original_radar
    assert collector._radar_closed is False
    assert collector.stop() is True



def test_collector_stops_between_symbol_requests_when_cancelled(tmp_path: Path):
    calls = []
    holder = {}

    def fetcher(symbol, timeframe, limit):
        calls.append(symbol)
        holder["collector"].stop_event.set()
        return _ohlcv()

    collector = PaperMarketCollector(
        settings={
            "polling_exchanges": [],
            "data_dir": str(tmp_path),
            "confluence": {
                "data_dir": str(tmp_path),
                "derivatives": {"enabled": False, "observational_only": True},
            },
        },
        symbols=["BTC/USDT", "ETH/USDT"],
        ohlcv_fetcher=fetcher,
        strategy=FakeStrategy(),
    )
    holder["collector"] = collector

    recorded = collector.collect_once()

    assert recorded == 0
    assert calls == ["BTC/USDT"]
    assert collector.snapshot()["cycles"] == 0
    assert collector.stop() is True



def test_compact_resource_policy_preserves_collection_and_defers_heavy_learning(tmp_path: Path):
    from types import SimpleNamespace

    class CompactManager:
        def refresh(self):
            return SimpleNamespace(profile="COMPACT", defer_heavy_jobs=True)

        def status(self):
            return {"snapshot": {"memory_available_mb": 400}, "policy": {"profile": "COMPACT"}}

    settings = {
        "interval_seconds": 5,
        "learning_interval_cycles": 1,
        "polling_exchanges": [],
        "data_dir": str(tmp_path),
        "adaptive_resources": {
            "enabled": True,
            "refresh_interval_seconds": 5,
            "compact_interval_seconds": 15,
            "compact_learning_interval_multiplier": 4,
        },
        "confluence": {
            "data_dir": str(tmp_path),
            "derivatives": {"enabled": False, "observational_only": True},
        },
    }
    collector = PaperMarketCollector(
        settings=settings,
        symbols=["BTC/USDT"],
        ohlcv_fetcher=lambda symbol, timeframe, limit: _ohlcv(),
        strategy=FakeStrategy(),
        resource_manager=CompactManager(),
    )
    heavy_calls = []
    collector._refresh_learning = lambda: heavy_calls.append("learning")
    collector._refresh_evidence_ledger = lambda: heavy_calls.append("ledger")
    collector._refresh_evidence_learning = lambda: heavy_calls.append("evidence")

    try:
        assert collector.collect_once() == 1
        state = collector.snapshot()
        assert state["cycles"] == 1
        assert state["adaptive_resources"]["profile"] == "COMPACT"
        assert state["effective_interval_seconds"] == 15
        assert state["adaptive_resources"]["defer_heavy_jobs"] is True
        assert heavy_calls == []
        assert state["durable_learning"]["order_authority"] is False
    finally:
        collector.stop()


def test_degraded_resource_probe_fails_conservatively_without_disabling_market_data(tmp_path: Path):
    class BrokenManager:
        def refresh(self):
            raise OSError("resource probe unavailable")

    collector = PaperMarketCollector(
        settings={
            "polling_exchanges": [],
            "data_dir": str(tmp_path),
            "learning_interval_cycles": 1,
            "adaptive_resources": {"enabled": True, "compact_interval_seconds": 12},
            "confluence": {
                "data_dir": str(tmp_path),
                "derivatives": {"enabled": False, "observational_only": True},
            },
        },
        symbols=["BTC/USDT"],
        ohlcv_fetcher=lambda symbol, timeframe, limit: _ohlcv(),
        strategy=FakeStrategy(),
        resource_manager=BrokenManager(),
    )
    heavy_calls = []
    collector._refresh_learning = lambda: heavy_calls.append("learning")
    collector._refresh_evidence_ledger = lambda: heavy_calls.append("ledger")
    collector._refresh_evidence_learning = lambda: heavy_calls.append("evidence")
    try:
        assert collector.collect_once() == 1
        state = collector.snapshot()
        assert state["cycles"] == 1
        assert state["adaptive_resources"]["state"] == "DEGRADED"
        assert state["adaptive_resources"]["defer_heavy_jobs"] is True
        assert state["effective_interval_seconds"] == 12
        assert heavy_calls == []
    finally:
        collector.stop()


def test_collector_snapshot_exposes_active_stage_and_shutdown_progress(tmp_path: Path):
    import threading

    entered = threading.Event()
    release = threading.Event()

    def blocked_fetcher(symbol, timeframe, limit):
        entered.set()
        release.wait(3)
        return _ohlcv()

    collector = PaperMarketCollector(
        settings={
            "interval_seconds": 2,
            "polling_exchanges": [],
            "data_dir": str(tmp_path),
            "shutdown_timeout_seconds": 1,
            "confluence": {"data_dir": str(tmp_path), "derivatives": {"enabled": False, "observational_only": True}},
        },
        symbols=["BTC/USDT"],
        ohlcv_fetcher=blocked_fetcher,
        strategy=FakeStrategy(),
    )
    collector.start()
    assert entered.wait(1)
    before = collector.snapshot()
    assert before["progress"]["stage"] == "ohlcv_public_request"
    assert before["progress"]["symbol"] == "BTC/USDT"

    stopped = collector.stop()
    assert stopped is False
    after = collector.snapshot()
    assert after["shutdown"]["requested"] is True
    assert after["shutdown"]["worker_alive"] is True
    assert after["shutdown"]["active_stage"] == "ohlcv_public_request"
    assert after["progress"]["worker_alive"] is True

    release.set()
    assert collector.thread is not None
    collector.thread.join(timeout=2)
    assert collector.stop() is True
    final = collector.snapshot()
    assert final["shutdown"]["worker_alive"] is False
    assert final["progress"]["stage"] == "idle"



def test_preflight_probe_ignores_stale_stop_event_and_closes_temporary_radar(monkeypatch, tmp_path):
    import threading
    from types import SimpleNamespace
    import PC_ENGINE.services.paper_market_collector as collector_module

    captured = {}

    class ProbeRadar:
        def __init__(self, **kwargs):
            captured["stop_event"] = kwargs["stop_event"]
            captured["closed"] = False

        def snapshot(self, stop_event=None):
            assert stop_event is captured["stop_event"]
            assert not stop_event.is_set()
            return ([SimpleNamespace(exchange="okx", observation_status="usable_for_descriptive_analysis_only")], [])

        def collection_metrics(self):
            return {"venues": {"okx": {"successes": 1}}}

        def close(self):
            captured["closed"] = True

    monkeypatch.setattr(collector_module, "MarketRadar", ProbeRadar)
    collector = object.__new__(PaperMarketCollector)
    collector._radar_closed = True
    collector.polling_exchanges = ["okx"]
    collector.symbols = ["BTC/USDT"]
    collector.data_dir = tmp_path
    collector.request_timeout_ms = 1000
    collector.stop_event = threading.Event()
    collector.stop_event.set()

    snapshots, metrics = collector.preflight_public_venues()

    assert snapshots[0].exchange == "okx"
    assert metrics["venues"]["okx"]["successes"] == 1
    assert captured["stop_event"] is not collector.stop_event
    assert captured["closed"] is True
    assert collector._radar_closed is True
