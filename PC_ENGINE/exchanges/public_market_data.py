from __future__ import annotations

import math
import re
from threading import Lock
from typing import Any, Mapping

import ccxt

from PC_ENGINE.exchanges.ccxt_client import configure_ccxt_transport

from PC_ENGINE.core.platform_connectors import (
    AccessMethod,
    ConnectorCategory,
    ConnectorHealth,
    ConnectorManifest,
)

_SYMBOL = re.compile(r"^[A-Z0-9]{2,20}/[A-Z0-9]{2,20}$")
_TIMEFRAME = re.compile(r"^(1m|3m|5m|15m|30m|1h|2h|4h|6h|12h|1d|3d|1w)$")
_ALLOWED_OPERATIONS = frozenset({
    "ticker", "ohlcv", "order_book", "trades", "funding_rate", "open_interest"
})
_CCXT_METHODS = {
    "ticker": "fetchTicker",
    "ohlcv": "fetchOHLCV",
    "order_book": "fetchOrderBook",
    "trades": "fetchTrades",
    "funding_rate": "fetchFundingRate",
    "open_interest": "fetchOpenInterest",
}


class PublicExchangeAdapterError(ValueError):
    """Raised for invalid or unsupported public market-data requests."""


_CREDENTIAL_FIELDS = frozenset({
    "apikey", "secret", "password", "uid", "token", "privatekey",
    "walletaddress", "accountid", "accesstoken", "refreshtoken",
    "clientid", "clientsecret", "passphrase", "twofa", "login",
})
_CREDENTIAL_ATTRIBUTES = (
    "apiKey", "secret", "password", "uid", "token", "privateKey",
    "walletAddress", "accountId", "accessToken", "refreshToken",
    "clientId", "clientSecret", "passphrase", "twofa", "login",
)


def _credential_key(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    return value.casefold().replace("_", "").replace("-", "")


def _credential_value_present(value: object) -> bool:
    if value is None:
        return False
    if isinstance(value, (str, bytes)):
        return len(value) > 0
    return True


def _contains_nonempty_credentials(
    value: object,
    *,
    max_depth: int = 8,
    max_nodes: int = 4096,
) -> bool:
    """Fail closed on credentials, cyclic/oversized structures or excessive depth."""
    pending: list[tuple[object, int]] = [(value, 0)]
    visited: set[int] = set()
    inspected = 0
    containers = (Mapping, list, tuple, set, frozenset)

    while pending:
        current, depth = pending.pop()
        inspected += 1
        if inspected > max_nodes or depth > max_depth:
            return True
        if not isinstance(current, containers):
            continue

        identity = id(current)
        if identity in visited:
            continue
        visited.add(identity)

        if isinstance(current, Mapping):
            for key, item in current.items():
                # Count scalar entries as well as nested containers. Otherwise a
                # huge flat config can evade the traversal bound without adding
                # anything to the pending-container stack.
                inspected += 1
                if inspected > max_nodes:
                    return True
                if _credential_key(key) in _CREDENTIAL_FIELDS and _credential_value_present(item):
                    return True
                if isinstance(item, containers):
                    pending.append((item, depth + 1))
        else:
            for item in current:
                inspected += 1
                if inspected > max_nodes:
                    return True
                if isinstance(item, containers):
                    pending.append((item, depth + 1))
    return False


def _require_unauthenticated_client(client: object) -> None:
    try:
        config = getattr(client, "config", None)
        if _contains_nonempty_credentials(config):
            raise PublicExchangeAdapterError("authenticated_client_not_allowed")
    except PublicExchangeAdapterError:
        raise
    except Exception:
        raise PublicExchangeAdapterError("client_credential_state_unreadable") from None

    for field in _CREDENTIAL_ATTRIBUTES:
        try:
            value = getattr(client, field, None)
        except Exception:
            raise PublicExchangeAdapterError("client_credential_state_unreadable") from None
        if _credential_value_present(value):
            raise PublicExchangeAdapterError("authenticated_client_not_allowed")



class CcxtPublicMarketDataAdapter:
    """Credential-free CCXT adapter exposing only bounded public market reads.

    It deliberately constructs an unauthenticated CCXT client and never exposes
    the client object. No private/account/order method is reachable through the
    request contract. Use official exchange endpoints through CCXT's public API.
    """

    def __init__(
        self,
        venue: str,
        *,
        timeout_ms: int = 8_000,
        client: Any | None = None,
        lock: Any | None = None,
    ) -> None:
        venue_id = str(venue or "").strip().lower()
        if venue_id not in ccxt.exchanges:
            raise PublicExchangeAdapterError("unsupported_exchange")
        if not 1_000 <= int(timeout_ms) <= 60_000:
            raise PublicExchangeAdapterError("invalid_timeout")
        exchange_type = getattr(ccxt, venue_id, None)
        if exchange_type is None:
            raise PublicExchangeAdapterError("unsupported_exchange")
        self.provider_id = f"ccxt.{venue_id}.spot"
        self.venue = venue_id
        self._client = configure_ccxt_transport(client if client is not None else exchange_type({
            "enableRateLimit": True,
            "timeout": int(timeout_ms),
            "options": {"defaultType": "spot"},
        }))
        _require_unauthenticated_client(self._client)
        self._lock = lock if lock is not None else Lock()

    @staticmethod
    def _symbol(request: Mapping[str, object]) -> str:
        symbol = request.get("symbol")
        if not isinstance(symbol, str):
            raise PublicExchangeAdapterError("symbol_required")
        normalized = symbol.strip().upper()
        if not _SYMBOL.fullmatch(normalized):
            raise PublicExchangeAdapterError("invalid_symbol")
        return normalized

    @staticmethod
    def _number(value: object) -> float | None:
        if value is None:
            return None
        try:
            result = float(value)
        except (TypeError, ValueError, OverflowError):
            return None
        return result if math.isfinite(result) else None

    def _require_supported(self, operation: str) -> None:
        has_map = getattr(self._client, "has", {})
        method = _CCXT_METHODS[operation]
        if operation in {"funding_rate", "open_interest"}:
            # Derivatives reads are enabled only for explicitly native support.
            # Missing/None and CCXT-emulated declarations fail closed.
            if not isinstance(has_map, Mapping) or has_map.get(method) is not True:
                raise PublicExchangeAdapterError("operation_unsupported_by_venue")
            return
        if isinstance(has_map, Mapping) and has_map.get(method) is False:
            raise PublicExchangeAdapterError("operation_unsupported_by_venue")

    def read(
        self,
        capability: str,
        request: Mapping[str, object],
        *,
        timeout_seconds: float,
    ) -> Mapping[str, object]:
        if capability != "public_market_data.read":
            raise PublicExchangeAdapterError("capability_not_supported")
        if not isinstance(request, Mapping):
            raise PublicExchangeAdapterError("invalid_request")
        operation = request.get("operation")
        if not isinstance(operation, str) or operation not in _ALLOWED_OPERATIONS:
            raise PublicExchangeAdapterError("operation_not_allowed")
        symbol = self._symbol(request)
        timeout = float(timeout_seconds)
        if not math.isfinite(timeout) or not 0.1 <= timeout <= 60:
            raise PublicExchangeAdapterError("invalid_timeout")

        with self._lock:
            self._require_supported(operation)
            self._client.timeout = max(100, int(timeout * 1000))
            if operation == "ticker":
                raw = self._client.fetch_ticker(symbol)
                if not isinstance(raw, Mapping):
                    raise PublicExchangeAdapterError("invalid_provider_response")
                return {
                    "venue": self.venue,
                    "symbol": symbol,
                    "operation": "ticker",
                    "timestamp": self._number(raw.get("timestamp")),
                    "last": self._number(raw.get("last")),
                    "bid": self._number(raw.get("bid")),
                    "ask": self._number(raw.get("ask")),
                    "high": self._number(raw.get("high")),
                    "low": self._number(raw.get("low")),
                    "base_volume": self._number(raw.get("baseVolume")),
                    "quote_volume": self._number(raw.get("quoteVolume")),
                }
            if operation == "trades":
                limit = request.get("limit", 100)
                if type(limit) is not int or not 1 <= limit <= 500:
                    raise PublicExchangeAdapterError("invalid_limit")
                trades = self._client.fetch_trades(symbol, limit=limit)
                if not isinstance(trades, (list, tuple)):
                    raise PublicExchangeAdapterError("invalid_provider_response")
                normalized_trades = []
                for trade in trades[:limit]:
                    if not isinstance(trade, Mapping):
                        continue
                    price = self._number(trade.get("price"))
                    amount = self._number(trade.get("amount"))
                    timestamp = self._number(trade.get("timestamp"))
                    if price is None or amount is None or price <= 0 or amount < 0:
                        continue
                    side = trade.get("side")
                    normalized_trades.append({
                        "id": str(trade.get("id"))[:128] if trade.get("id") is not None else None,
                        "timestamp": timestamp,
                        "side": side if side in ("buy", "sell") else None,
                        "price": price,
                        "amount": amount,
                        "cost": self._number(trade.get("cost")),
                    })
                return {
                    "venue": self.venue,
                    "symbol": symbol,
                    "operation": "trades",
                    "trades": normalized_trades,
                }
            if operation == "funding_rate":
                raw = self._client.fetch_funding_rate(symbol)
                if not isinstance(raw, Mapping):
                    raise PublicExchangeAdapterError("invalid_provider_response")
                funding_rate = self._number(raw.get("fundingRate"))
                if funding_rate is None:
                    raise PublicExchangeAdapterError("invalid_provider_response")
                return {
                    "venue": self.venue,
                    "symbol": symbol,
                    "operation": "funding_rate",
                    "funding_rate": funding_rate,
                    "funding_timestamp": self._number(raw.get("fundingTimestamp")),
                    "timestamp": self._number(raw.get("timestamp")),
                    "mark_price": self._number(raw.get("markPrice")),
                    "index_price": self._number(raw.get("indexPrice")),
                }
            if operation == "open_interest":
                raw = self._client.fetch_open_interest(symbol)
                if not isinstance(raw, Mapping):
                    raise PublicExchangeAdapterError("invalid_provider_response")
                amount = self._number(raw.get("openInterestAmount"))
                value = self._number(raw.get("openInterestValue"))
                if amount is None and value is None:
                    raise PublicExchangeAdapterError("invalid_provider_response")
                if amount is not None and amount < 0:
                    raise PublicExchangeAdapterError("invalid_provider_response")
                if value is not None and value < 0:
                    raise PublicExchangeAdapterError("invalid_provider_response")
                return {
                    "venue": self.venue,
                    "symbol": symbol,
                    "operation": "open_interest",
                    "open_interest_amount": amount,
                    "open_interest_value": value,
                    "timestamp": self._number(raw.get("timestamp")),
                }
            if operation == "ohlcv":
                timeframe = request.get("timeframe", "1h")
                if not isinstance(timeframe, str) or not _TIMEFRAME.fullmatch(timeframe):
                    raise PublicExchangeAdapterError("invalid_timeframe")
                limit = request.get("limit", 100)
                if type(limit) is not int or not 1 <= limit <= 500:
                    raise PublicExchangeAdapterError("invalid_limit")
                candles = self._client.fetch_ohlcv(
                    symbol, timeframe=timeframe, limit=limit
                )
                if not isinstance(candles, (list, tuple)):
                    raise PublicExchangeAdapterError("invalid_provider_response")
                normalized = []
                for candle in candles[:limit]:
                    if not isinstance(candle, (list, tuple)) or len(candle) < 6:
                        continue
                    values = [self._number(item) for item in candle[:6]]
                    if any(item is None for item in values):
                        continue
                    normalized.append(values)
                return {
                    "venue": self.venue,
                    "symbol": symbol,
                    "operation": "ohlcv",
                    "timeframe": timeframe,
                    "candles": normalized,
                }
            depth = request.get("limit", 20)
            if type(depth) is not int or not 1 <= depth <= 50:
                raise PublicExchangeAdapterError("invalid_limit")
            book = self._client.fetch_order_book(symbol, limit=depth)
            if not isinstance(book, Mapping):
                raise PublicExchangeAdapterError("invalid_provider_response")

            def levels(name: str) -> list[list[float]]:
                raw_levels = book.get(name, [])
                if not isinstance(raw_levels, (list, tuple)):
                    return []
                result = []
                for level in raw_levels[:depth]:
                    if not isinstance(level, (list, tuple)) or len(level) < 2:
                        continue
                    price, amount = self._number(level[0]), self._number(level[1])
                    if price is not None and amount is not None and price > 0 and amount >= 0:
                        result.append([price, amount])
                return result

            return {
                "venue": self.venue,
                "symbol": symbol,
                "operation": "order_book",
                "timestamp": self._number(book.get("timestamp")),
                "bids": levels("bids"),
                "asks": levels("asks"),
            }


def build_public_exchange_connector(
    venue: str,
    *,
    timeout_ms: int = 8_000,
    client: Any | None = None,
    lock: Any | None = None,
    requests_per_minute: int = 12,
) -> tuple[ConnectorManifest, CcxtPublicMarketDataAdapter]:
    """Build a provider-neutral manifest and a public-only adapter for any CCXT venue."""
    try:
        rate_limit = int(requests_per_minute)
    except (TypeError, ValueError, OverflowError):
        raise PublicExchangeAdapterError("invalid_rate_limit") from None
    if not 1 <= rate_limit <= 120:
        raise PublicExchangeAdapterError("invalid_rate_limit")
    adapter = CcxtPublicMarketDataAdapter(
        venue, timeout_ms=timeout_ms, client=client, lock=lock
    )
    manifest = ConnectorManifest(
        provider_id=adapter.provider_id,
        display_name=f"{adapter.venue.upper()} public market data",
        category=ConnectorCategory.MARKET_DATA,
        access_method=AccessMethod.OFFICIAL_API,
        capabilities=frozenset({"public_market_data.read"}),
        requests_per_minute=rate_limit,
        request_timeout_seconds=min(60.0, max(0.1, timeout_ms / 1000)),
        health=ConnectorHealth.AVAILABLE,
        adapter_version="1",
    )
    return manifest, adapter
