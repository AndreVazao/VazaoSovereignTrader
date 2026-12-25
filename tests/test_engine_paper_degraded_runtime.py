from __future__ import annotations

from PC_ENGINE.core.engine import RuntimeState, SovereignEngine
from PC_ENGINE.services.watchdog import WatchdogStatus


class Venue:
    def __init__(self, name: str):
        self.name = name


class WatchdogProbe:
    def __init__(self, outcomes: dict[str, bool]):
        self.outcomes = outcomes
        self.checked = []

    def check_exchange(self, exchange, _symbol):
        self.checked.append(exchange.name)
        ok = self.outcomes.get(exchange.name, False)
        return WatchdogStatus(ok, "ok" if ok else "venue unavailable", 123)


def _paper_engine(outcomes: dict[str, bool]):
    engine = object.__new__(SovereignEngine)
    engine.mode = "PAPER"
    engine.config = {
        "symbols": ["BTC/USDT"],
        "watchdog": {"enabled": True, "internet_check_interval_cycles": 1},
    }
    engine.cycle_count = 0
    engine.exchanges = {"binance": Venue("binance")}
    engine._paper_public_exchange_adapters = {
        "bingx": Venue("bingx"),
        "coinbase": Venue("coinbase"),
        "okx": Venue("okx"),
    }
    engine._paper_active_exchange = engine.exchanges["binance"]
    engine._paper_exchange_by_symbol = {
        "BTC/USDT": engine.exchanges["binance"],
        "ETH/USDT": engine.exchanges["binance"],
    }
    engine.watchdog = WatchdogProbe(outcomes)
    engine.state = RuntimeState(status="RUNNING")
    engine.log = lambda *_args, **_kwargs: None
    return engine


def test_paper_watchdog_degrades_around_binance_and_selects_healthy_public_venue():
    engine = _paper_engine({
        "binance": False,
        "bingx": True,
        "coinbase": True,
        "okx": True,
    })
    engine.config["symbols"] = ["BTC/USDT", "ETH/USDT"]

    allowed = engine._watchdog_gate(engine.exchanges["binance"])

    assert allowed is True
    assert engine.state.status == "RUNNING"
    assert engine.state.operational["paper_market_data"]["state"] == "DEGRADED"
    assert engine.state.operational["paper_market_data"]["action"] == "CONTINUE_PAPER_HOLD"
    assert engine.state.operational["paper_market_data"]["unavailable_venues"] == ["binance"]
    assert engine._main_exchange().name == "bingx"
    assert engine._paper_exchange_for_symbol("BTC/USDT").name == "bingx"
    assert engine._paper_exchange_for_symbol("ETH/USDT").name == "bingx"
    assert engine.state.operational.get("safe_mode_latched", False) is False


def test_paper_watchdog_holds_without_setting_financial_safe_mode_when_all_venues_fail():
    engine = _paper_engine({
        "binance": False,
        "bingx": False,
        "coinbase": False,
        "okx": False,
    })

    allowed = engine._watchdog_gate(engine.exchanges["binance"])

    assert allowed is False
    assert engine.state.status == "RUNNING"
    assert engine.state.operational["paper_market_data"]["state"] == "UNAVAILABLE"
    assert engine.state.operational["paper_market_data"]["action"] == "HOLD_NO_PUBLIC_DATA"
    assert engine.state.operational.get("safe_mode_latched", False) is False


def test_paper_engine_can_start_after_data_degradation_without_safe_mode_latch(monkeypatch):
    import threading
    import PC_ENGINE.core.engine as engine_module

    class FakeThread:
        def __init__(self, *args, **kwargs):
            self.args = args
            self.kwargs = kwargs
            self.started = False

        def start(self):
            self.started = True

        def is_alive(self):
            return self.started

    class Collector:
        started = False

        def start(self):
            self.started = True

    engine = object.__new__(SovereignEngine)
    engine._closed = False
    engine.thread = None
    engine.research_thread = None
    engine.mode = "PAPER"
    engine.paper = True
    engine.config = {
        "engine": {"preflight_required": True},
        "research": {"enabled": False},
    }
    engine.state = RuntimeState(status="RUNNING")
    engine.state.operational["paper_market_data"] = {
        "state": "DEGRADED",
        "action": "CONTINUE_PAPER_HOLD",
    }
    engine.state.execution_intents = {}
    engine.stop_event = threading.Event()
    engine.research_stop_event = threading.Event()
    engine.paper_collector = Collector()
    engine.connector_registry_ready = False
    engine.run_preflight = lambda: {"ok": True, "warnings": ["Binance unavailable"]}
    engine._sync_shared_intelligence_before_start = lambda: None
    engine._publish_observer_snapshot = lambda: None
    engine._refresh_public_connector_registry = lambda: None
    engine.log = lambda *_args, **_kwargs: None
    monkeypatch.setattr(engine_module.threading, "Thread", FakeThread)

    engine.start()

    assert engine.state.status == "RUNNING"
    assert engine.paper_collector.started is True
    assert engine.thread.started is True
    assert engine.state.operational.get("safe_mode_latched", False) is False



def test_paper_start_without_any_public_venue_is_held_without_financial_latch():
    engine = object.__new__(SovereignEngine)
    engine._closed = False
    engine.thread = None
    engine.research_thread = None
    engine.mode = "PAPER"
    engine.config = {"engine": {"preflight_required": True}}
    engine.state = RuntimeState(status="OFF")
    engine.state.execution_intents = {}
    engine.state.operational = {}
    engine.run_preflight = lambda: {
        "ok": False,
        "errors": ["insufficient healthy PAPER public venues: 0 available, 1 required"],
    }
    engine.log = lambda *_args, **_kwargs: None

    engine.start()

    assert engine.state.status == "OFF"
    assert engine.state.operational["paper_market_data"]["action"] == "HOLD_NO_PUBLIC_DATA"
    assert engine.state.operational.get("safe_mode_latched", False) is False



def test_partial_paper_data_degradation_holds_new_entries_but_not_runtime():
    engine = _paper_engine({"binance": False, "bingx": True, "coinbase": True, "okx": True})
    assert engine._watchdog_gate(engine.exchanges["binance"]) is True

    assert engine._paper_degraded_entry_hold() is True
    assert engine.state.status == "RUNNING"


def test_full_healthy_paper_venues_do_not_force_degraded_entry_hold():
    engine = _paper_engine({"binance": True, "bingx": True, "coinbase": True, "okx": True})
    assert engine._watchdog_gate(engine.exchanges["binance"]) is True

    assert engine._paper_degraded_entry_hold() is False





def test_paper_market_data_starts_unknown_and_holds_until_first_watchdog():
    state = RuntimeState()
    market_data = state.operational["paper_market_data"]

    assert market_data["state"] == "UNKNOWN"
    assert market_data["action"] == "HOLD_UNTIL_FIRST_WATCHDOG"
    assert market_data["private_account_access"] is False
    assert market_data["order_authority"] is False

    engine = _paper_engine({"binance": True, "bingx": True, "coinbase": True, "okx": True})
    engine.state = state
    assert engine._paper_degraded_entry_hold() is True

    assert engine._watchdog_gate(engine.exchanges["binance"]) is True
    assert engine.state.operational["paper_market_data"]["state"] == "HEALTHY"
    assert engine._paper_degraded_entry_hold() is False


def test_paper_engine_routes_symbols_to_their_own_healthy_public_venues():
    engine = _paper_engine({"binance": False, "bingx": True, "coinbase": True, "okx": True})
    engine._paper_exchange_by_symbol = {
        "BTC/USDT": engine._paper_public_exchange_adapters["bingx"],
        "ETH/USDT": engine._paper_public_exchange_adapters["okx"],
    }

    assert engine._paper_exchange_for_symbol("BTC/USDT").name == "bingx"
    assert engine._paper_exchange_for_symbol("ETH/USDT").name == "okx"
