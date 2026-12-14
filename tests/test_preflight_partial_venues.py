from __future__ import annotations

from types import SimpleNamespace

from PC_ENGINE.core.preflight import PreflightChecker


class Rules:
    def load_symbol_rules(self, _exchange, _symbol):
        return None


class Exchange:
    def __init__(self, *, ticker_error: Exception | None = None, price: float = 100.0):
        self.ticker_error = ticker_error
        self.price = price

    def fetch_balance(self):
        return {"free": {"USDT": 1000.0}}

    def fetch_ticker(self, _symbol):
        if self.ticker_error:
            raise self.ticker_error
        return {"last": self.price}


def test_paper_preflight_degrades_failed_venue_when_another_is_usable():
    result = PreflightChecker({"mode": "PAPER", "symbols": ["BTC/USDT"]}, Rules()).run({
        "binance": Exchange(ticker_error=OSError("geo blocked")),
        "okx": Exchange(),
    })
    assert result.ok is True
    assert result.errors == []
    assert result.venue_health["binance"]["usable"] is False
    assert result.venue_health["okx"]["usable"] is True
    assert any("binance" in warning and "geo blocked" in warning for warning in result.warnings)


def test_paper_preflight_fails_closed_when_no_configured_venue_is_usable():
    result = PreflightChecker({"mode": "PAPER", "symbols": ["BTC/USDT"]}, Rules()).run({
        "binance": Exchange(ticker_error=OSError("geo blocked")),
    })
    assert result.ok is False
    assert any("no configured exchange passed" in error for error in result.errors)
    assert result.venue_health["binance"]["usable"] is False


def test_real_preflight_remains_strict_when_one_venue_fails():
    result = PreflightChecker({"mode": "REAL", "symbols": ["BTC/USDT"]}, Rules()).run({
        "binance": Exchange(ticker_error=OSError("venue unavailable")),
        "okx": Exchange(),
    })
    assert result.ok is False
    assert any("binance" in error for error in result.errors)
    assert result.venue_health["okx"]["usable"] is True


def test_engine_paper_preflight_falls_back_to_healthy_radar_venues():
    import threading
    from PC_ENGINE.core.engine import RuntimeState, SovereignEngine

    class Radar:
        def snapshot(self, stop_event=None):
            return ([SimpleNamespace(exchange="okx", symbol="BTC/USDT", observation_status="usable_for_descriptive_analysis_only")], [])
        def collection_metrics(self):
            return {"venues": {"okx": {"successes": 1}}}

    engine = object.__new__(SovereignEngine)
    engine.config = {"mode": "PAPER", "symbols": ["BTC/USDT"], "radar": {"min_healthy_venues": 1}}
    engine.mode = "PAPER"
    engine.exchanges = {"binance": Exchange(ticker_error=OSError("geo blocked"))}
    engine.rules = Rules()
    engine.paper_collector = SimpleNamespace(radar=Radar())
    engine._paper_public_exchange_adapters = {"okx": Exchange()}
    engine.state = RuntimeState()
    engine.lock = threading.RLock()
    engine.preflight_done = False
    engine.log = lambda *_args, **_kwargs: None

    result = engine.run_preflight()
    assert result["ok"] is True
    assert result["errors"] == []
    assert result["paper_public_data"]["healthy_venues"] == ["okx"]
    assert any("binance" in warning for warning in result["warnings"])


def test_engine_paper_preflight_fails_closed_when_radar_has_no_usable_venue():
    import threading
    from PC_ENGINE.core.engine import RuntimeState, SovereignEngine

    class Radar:
        def snapshot(self, stop_event=None):
            return ([], [])
        def collection_metrics(self):
            return {"venues": {"binance": {"errors": 5}}}

    engine = object.__new__(SovereignEngine)
    engine.config = {"mode": "PAPER", "symbols": ["BTC/USDT"], "radar": {"min_healthy_venues": 1}}
    engine.mode = "PAPER"
    engine.exchanges = {"binance": Exchange(ticker_error=OSError("geo blocked"))}
    engine.rules = Rules()
    engine.paper_collector = SimpleNamespace(radar=Radar())
    engine.state = RuntimeState()
    engine.lock = threading.RLock()
    engine.preflight_done = False
    engine.log = lambda *_args, **_kwargs: None

    result = engine.run_preflight()
    assert result["ok"] is False
    assert any("insufficient healthy PAPER public venues" in error for error in result["errors"])
