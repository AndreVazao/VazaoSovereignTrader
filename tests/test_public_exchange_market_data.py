from __future__ import annotations

import pytest

from PC_ENGINE.exchanges import public_market_data as module


class FakeExchange:
    def __init__(self, config):
        self.config = config
        self.timeout = config["timeout"]
        self.calls = []
        self.has = {
            "fetchTicker": True,
            "fetchOHLCV": True,
            "fetchOrderBook": True,
            "fetchTrades": True,
            "fetchFundingRate": True,
            "fetchOpenInterest": True,
        }

    def fetch_ticker(self, symbol):
        self.calls.append(("ticker", symbol))
        return {
            "timestamp": 1000, "last": 10, "bid": 9.9, "ask": 10.1,
            "high": 12, "low": 8, "baseVolume": 20, "quoteVolume": 200,
        }

    def fetch_ohlcv(self, symbol, timeframe, limit):
        self.calls.append(("ohlcv", symbol, timeframe, limit))
        return [[1000, 1, 2, 0.5, 1.5, 10]] * limit

    def fetch_order_book(self, symbol, limit):
        self.calls.append(("order_book", symbol, limit))
        return {"timestamp": 1000, "bids": [[9.9, 2]], "asks": [[10.1, 3]]}

    def fetch_trades(self, symbol, limit):
        self.calls.append(("trades", symbol, limit))
        return [
            {"id": "trade-1", "timestamp": 1000, "side": "buy", "price": 10, "amount": 2, "cost": 20},
            {"id": "bad", "timestamp": 1001, "side": "unknown", "price": float("nan"), "amount": 1, "cost": None},
        ][:limit]

    def fetch_funding_rate(self, symbol):
        self.calls.append(("funding_rate", symbol))
        return {
            "fundingRate": 0.0001, "fundingTimestamp": 2000,
            "timestamp": 1000, "markPrice": 101, "indexPrice": 100,
            "info": {"private": "must_not_escape"},
        }

    def fetch_open_interest(self, symbol):
        self.calls.append(("open_interest", symbol))
        return {
            "openInterestAmount": 25, "openInterestValue": 2500,
            "timestamp": 1000, "info": {"private": "must_not_escape"},
        }


@pytest.fixture
def adapter(monkeypatch):
    monkeypatch.setattr(module.ccxt, "exchanges", ["binance", "okx", "coinbase"])
    monkeypatch.setattr(module.ccxt, "binance", FakeExchange, raising=False)
    monkeypatch.setattr(module.ccxt, "okx", FakeExchange, raising=False)
    monkeypatch.setattr(module.ccxt, "coinbase", FakeExchange, raising=False)
    return module.CcxtPublicMarketDataAdapter("binance")


def test_public_adapter_normalizes_ticker_without_credentials(adapter):
    result = adapter.read(
        "public_market_data.read", {"operation": "ticker", "symbol": "BTC/USDT"},
        timeout_seconds=3,
    )
    assert result["last"] == 10.0
    assert result["venue"] == "binance"
    assert adapter._client.config.keys() == {"enableRateLimit", "timeout", "options"}
    assert adapter._client.calls == [("ticker", "BTC/USDT")]
    assert adapter._client.timeout == 3000


def test_public_adapter_normalizes_bounded_public_trades(adapter):
    result = adapter.read(
        "public_market_data.read",
        {"operation": "trades", "symbol": "BTC/USDT", "limit": 10},
        timeout_seconds=4,
    )
    assert result["operation"] == "trades"
    assert result["trades"] == [{
        "id": "trade-1",
        "timestamp": 1000.0,
        "side": "buy",
        "price": 10.0,
        "amount": 2.0,
        "cost": 20.0,
    }]
    assert adapter._client.calls[-1] == ("trades", "BTC/USDT", 10)


def test_public_adapter_normalizes_public_funding_rate(adapter):
    result = adapter.read(
        "public_market_data.read",
        {"operation": "funding_rate", "symbol": "BTC/USDT"},
        timeout_seconds=4,
    )
    assert result == {
        "venue": "binance",
        "symbol": "BTC/USDT",
        "operation": "funding_rate",
        "funding_rate": 0.0001,
        "funding_timestamp": 2000.0,
        "timestamp": 1000.0,
        "mark_price": 101.0,
        "index_price": 100.0,
    }
    assert adapter._client.calls[-1] == ("funding_rate", "BTC/USDT")


def test_public_adapter_normalizes_public_open_interest(adapter):
    result = adapter.read(
        "public_market_data.read",
        {"operation": "open_interest", "symbol": "BTC/USDT"},
        timeout_seconds=4,
    )
    assert result == {
        "venue": "binance",
        "symbol": "BTC/USDT",
        "operation": "open_interest",
        "open_interest_amount": 25.0,
        "open_interest_value": 2500.0,
        "timestamp": 1000.0,
    }
    assert adapter._client.calls[-1] == ("open_interest", "BTC/USDT")


@pytest.mark.parametrize("operation,method", [
    ("funding_rate", "fetchFundingRate"),
    ("open_interest", "fetchOpenInterest"),
])
def test_derivatives_public_operations_fail_closed_when_unsupported(adapter, operation, method):
    adapter._client.has = {method: False}
    with pytest.raises(module.PublicExchangeAdapterError, match="operation_unsupported_by_venue"):
        adapter.read(
            "public_market_data.read",
            {"operation": operation, "symbol": "BTC/USDT"},
            timeout_seconds=4,
        )


@pytest.mark.parametrize("declared", ["emulated", None])
@pytest.mark.parametrize("operation,method", [
    ("funding_rate", "fetchFundingRate"),
    ("open_interest", "fetchOpenInterest"),
])
def test_derivatives_public_operations_require_native_support(adapter, operation, method, declared):
    adapter._client.has = {method: declared}
    with pytest.raises(module.PublicExchangeAdapterError, match="operation_unsupported_by_venue"):
        adapter.read(
            "public_market_data.read",
            {"operation": operation, "symbol": "BTC/USDT"},
            timeout_seconds=4,
        )


def test_public_adapter_rejects_authenticated_injected_client(adapter):
    adapter._client.config["apiKey"] = "must-not-be-accepted"
    with pytest.raises(module.PublicExchangeAdapterError, match="authenticated_client_not_allowed"):
        module.CcxtPublicMarketDataAdapter("binance", client=adapter._client)


def test_public_adapter_rejects_nonfinite_funding_rate(adapter):
    adapter._client.fetch_funding_rate = lambda symbol: {"fundingRate": float("nan")}
    with pytest.raises(module.PublicExchangeAdapterError, match="invalid_provider_response"):
        adapter.read(
            "public_market_data.read",
            {"operation": "funding_rate", "symbol": "BTC/USDT"},
            timeout_seconds=4,
        )


def test_public_adapter_rejects_negative_open_interest(adapter):
    adapter._client.fetch_open_interest = lambda symbol: {"openInterestAmount": -1}
    with pytest.raises(module.PublicExchangeAdapterError, match="invalid_provider_response"):
        adapter.read(
            "public_market_data.read",
            {"operation": "open_interest", "symbol": "BTC/USDT"},
            timeout_seconds=4,
        )


def test_public_adapter_rejects_unsupported_trade_endpoint(adapter):
    adapter._client.has = {"fetchTrades": False}
    with pytest.raises(module.PublicExchangeAdapterError, match="operation_unsupported_by_venue"):
        adapter.read(
            "public_market_data.read",
            {"operation": "trades", "symbol": "BTC/USDT"},
            timeout_seconds=4,
        )


@pytest.mark.parametrize("limit", [0, -1, 501, True])
def test_public_trade_limit_is_bounded(adapter, limit):
    with pytest.raises(module.PublicExchangeAdapterError, match="invalid_limit"):
        adapter.read(
            "public_market_data.read",
            {"operation": "trades", "symbol": "BTC/USDT", "limit": limit},
            timeout_seconds=4,
        )


def test_public_adapter_bounds_ohlcv_and_normalizes_rows(adapter):
    result = adapter.read(
        "public_market_data.read",
        {"operation": "ohlcv", "symbol": "ETH/USDT", "timeframe": "5m", "limit": 3},
        timeout_seconds=5,
    )
    assert len(result["candles"]) == 3
    assert result["candles"][0] == [1000.0, 1.0, 2.0, 0.5, 1.5, 10.0]


def test_public_adapter_bounds_order_book_depth(adapter):
    result = adapter.read(
        "public_market_data.read",
        {"operation": "order_book", "symbol": "BTC/USDT", "limit": 10},
        timeout_seconds=4,
    )
    assert result["bids"] == [[9.9, 2.0]]
    assert result["asks"] == [[10.1, 3.0]]


@pytest.mark.parametrize("payload", [
    {"operation": "create_order", "symbol": "BTC/USDT"},
    {"operation": "fetch_balance", "symbol": "BTC/USDT"},
    {"operation": "cancel_order", "symbol": "BTC/USDT"},
])
def test_private_and_mutating_operations_are_not_exposed(adapter, payload):
    with pytest.raises(module.PublicExchangeAdapterError, match="operation_not_allowed"):
        adapter.read("public_market_data.read", payload, timeout_seconds=3)


def test_unknown_capability_is_rejected(adapter):
    with pytest.raises(module.PublicExchangeAdapterError, match="capability_not_supported"):
        adapter.read("balances.read", {"operation": "ticker", "symbol": "BTC/USDT"}, timeout_seconds=3)


@pytest.mark.parametrize("payload", [
    {"operation": "ticker", "symbol": "../../account"},
    {"operation": "ohlcv", "symbol": "BTC/USDT", "timeframe": "1s", "limit": 10},
    {"operation": "ohlcv", "symbol": "BTC/USDT", "timeframe": "1h", "limit": 501},
    {"operation": "order_book", "symbol": "BTC/USDT", "limit": 1000},
])
def test_invalid_symbols_timeframes_and_limits_fail_closed(adapter, payload):
    with pytest.raises(module.PublicExchangeAdapterError):
        adapter.read("public_market_data.read", payload, timeout_seconds=3)


def test_factory_supports_multiple_ccxt_venues(monkeypatch):
    monkeypatch.setattr(module.ccxt, "exchanges", ["binance", "okx", "coinbase"])
    monkeypatch.setattr(module.ccxt, "binance", FakeExchange, raising=False)
    monkeypatch.setattr(module.ccxt, "okx", FakeExchange, raising=False)
    manifest, instance = module.build_public_exchange_connector("okx")
    assert manifest.provider_id == "ccxt.okx.spot"
    assert manifest.capabilities == frozenset({"public_market_data.read"})
    assert manifest.requests_per_minute == 12
    assert instance.venue == "okx"


def test_factory_rejects_unknown_exchange(monkeypatch):
    monkeypatch.setattr(module.ccxt, "exchanges", ["binance"])
    with pytest.raises(module.PublicExchangeAdapterError, match="unsupported_exchange"):
        module.build_public_exchange_connector("unknown")


def test_public_adapter_reuses_existing_radar_client_and_lock(adapter):
    from threading import Lock

    existing_client = adapter._client
    shared_lock = Lock()
    manifest, shared_adapter = module.build_public_exchange_connector(
        "binance",
        timeout_ms=5000,
        client=existing_client,
        lock=shared_lock,
    )

    assert manifest.provider_id == "ccxt.binance.spot"
    assert shared_adapter._client is existing_client
    assert shared_adapter._lock is shared_lock
    result = shared_adapter.read(
        "public_market_data.read",
        {"operation": "ticker", "symbol": "BTC/USDT"},
        timeout_seconds=5,
    )
    assert result["venue"] == "binance"
    assert existing_client.calls[-1] == ("ticker", "BTC/USDT")


@pytest.mark.parametrize("rate_limit", [0, -1, 121, "invalid"])
def test_factory_rejects_unsafe_public_request_rate(rate_limit, monkeypatch):
    monkeypatch.setattr(module.ccxt, "exchanges", ["binance"])
    monkeypatch.setattr(module.ccxt, "binance", FakeExchange, raising=False)
    with pytest.raises(module.PublicExchangeAdapterError, match="invalid_rate_limit"):
        module.build_public_exchange_connector(
            "binance", requests_per_minute=rate_limit
        )


def test_public_connector_factory_default_rate_limit_is_enforced(adapter):
    from threading import Lock

    from PC_ENGINE.core.connector_runtime import ConnectorRegistry

    manifest, public_adapter = module.build_public_exchange_connector(
        "binance",
        client=adapter._client,
        lock=Lock(),
    )
    registry = ConnectorRegistry()
    grants = frozenset({"public_market_data.read"})
    registry.register(
        manifest,
        public_adapter,
        owner_grants=grants,
        provider_verified=grants,
    )

    results = [
        registry.execute_read(
            "ccxt.binance.spot",
            "public_market_data.read",
            {"operation": "ticker", "symbol": "BTC/USDT"},
        )
        for _ in range(13)
    ]

    assert sum(result.ok for result in results) == 12
    assert sum(result.error == "rate_limited" for result in results) == 1
    assert len(adapter._client.calls) == 12


@pytest.mark.parametrize("operation,method", [
    ("ticker", "fetchTicker"),
    ("ohlcv", "fetchOHLCV"),
    ("order_book", "fetchOrderBook"),
    ("trades", "fetchTrades"),
])
def test_public_adapter_rejects_every_explicitly_unsupported_endpoint(adapter, operation, method):
    adapter._client.has = {method: False}
    with pytest.raises(module.PublicExchangeAdapterError, match="operation_unsupported_by_venue"):
        adapter.read(
            "public_market_data.read",
            {"operation": operation, "symbol": "BTC/USDT"},
            timeout_seconds=4,
        )


def test_public_adapter_rejects_malformed_trade_payload(adapter):
    adapter._client.fetch_trades = lambda symbol, limit: None
    with pytest.raises(module.PublicExchangeAdapterError, match="invalid_provider_response"):
        adapter.read(
            "public_market_data.read",
            {"operation": "trades", "symbol": "BTC/USDT"},
            timeout_seconds=4,
        )

@pytest.mark.parametrize("config", [
    {"options": [{"nested": {"apiKey": "secret"}}]},
    {"OPTIONS": {"APIKEY": "secret"}},
    {"account": {"credentials": {"private_key": "secret"}}},
    {"options": {"accessToken": "secret"}},
])
def test_public_adapter_rejects_credentials_in_nested_or_aliased_config(adapter, config):
    adapter._client.config = config
    with pytest.raises(
        module.PublicExchangeAdapterError,
        match="authenticated_client_not_allowed",
    ):
        module.CcxtPublicMarketDataAdapter("binance", client=adapter._client)


def test_public_adapter_rejects_excessively_nested_client_config(adapter):
    nested = {"leaf": {"apiKey": "secret"}}
    for _ in range(12):
        nested = {"next": nested}
    adapter._client.config = nested
    with pytest.raises(
        module.PublicExchangeAdapterError,
        match="authenticated_client_not_allowed",
    ):
        module.CcxtPublicMarketDataAdapter("binance", client=adapter._client)


def test_public_adapter_rejects_unreadable_config_property():
    class UnreadableConfigClient:
        @property
        def config(self):
            raise RuntimeError("config unavailable")

    with pytest.raises(
        module.PublicExchangeAdapterError,
        match="client_credential_state_unreadable",
    ):
        module.CcxtPublicMarketDataAdapter(
            "binance",
            client=UnreadableConfigClient(),
        )


def test_public_adapter_checks_canonical_ccxt_credential_attributes(adapter):
    adapter._client.config = {}
    adapter._client.apiKey = "attribute-secret"
    with pytest.raises(
        module.PublicExchangeAdapterError,
        match="authenticated_client_not_allowed",
    ):
        module.CcxtPublicMarketDataAdapter("binance", client=adapter._client)

def test_public_adapter_accepts_empty_cyclic_config_without_recursion(adapter):
    cyclic = {}
    cyclic["self"] = cyclic
    adapter._client.config = cyclic
    module.CcxtPublicMarketDataAdapter("binance", client=adapter._client)


def test_public_adapter_rejects_oversized_config_tree(adapter):
    adapter._client.config = {f"node_{index}": {} for index in range(5000)}
    with pytest.raises(
        module.PublicExchangeAdapterError,
        match="authenticated_client_not_allowed",
    ):
        module.CcxtPublicMarketDataAdapter("binance", client=adapter._client)


def test_public_adapter_rejects_login_credential_alias(adapter):
    adapter._client.config = {"options": {"LOGIN": "account-user"}}
    with pytest.raises(
        module.PublicExchangeAdapterError,
        match="authenticated_client_not_allowed",
    ):
        module.CcxtPublicMarketDataAdapter("binance", client=adapter._client)


def test_public_adapter_rejects_config_mapping_that_raises_during_iteration():
    from collections.abc import Mapping

    class BrokenMapping(Mapping):
        def __getitem__(self, key):
            raise RuntimeError("unreadable")

        def __iter__(self):
            raise RuntimeError("unreadable")

        def __len__(self):
            return 1

    class BrokenConfigClient:
        config = BrokenMapping()

    with pytest.raises(
        module.PublicExchangeAdapterError,
        match="client_credential_state_unreadable",
    ):
        module.CcxtPublicMarketDataAdapter("binance", client=BrokenConfigClient())


@pytest.mark.parametrize("config", [
    {f"scalar_{index}": index for index in range(5000)},
    list(range(5000)),
])
def test_public_adapter_rejects_oversized_scalar_only_config(adapter, config):
    adapter._client.config = config
    with pytest.raises(
        module.PublicExchangeAdapterError,
        match="authenticated_client_not_allowed",
    ):
        module.CcxtPublicMarketDataAdapter("binance", client=adapter._client)
