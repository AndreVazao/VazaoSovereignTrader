from __future__ import annotations

import os
import threading
from typing import Any, Dict, List
from urllib.parse import urlsplit

import ccxt

from .base import ExchangeClient


class CcxtExchangeClient(ExchangeClient):
    def __init__(
        self,
        name: str,
        key_env: str,
        private_env: str,
        paper: bool = True,
        timeout_ms: int = 8000,
    ):
        self.name = name
        self.paper = paper
        exchange_cls = getattr(ccxt, name)
        key = os.getenv(key_env, "")
        private = os.getenv(private_env, "")
        params: Dict[str, Any] = {
            "enableRateLimit": True,
            "timeout": max(1000, min(60000, int(timeout_ms))),
        }
        if key and private:
            params.update({"apiKey": key, "secret": private})
        self.client = exchange_cls(params)
        # Do not inherit ambient HTTP(S)_PROXY or .netrc settings. A deliberate,
        # credential-free VST proxy can be supplied explicitly without enabling
        # requests.Session.trust_env or weakening destination TLS verification.
        session = getattr(self.client, "session", None)
        if session is not None and hasattr(session, "trust_env"):
            session.trust_env = False
        explicit_proxy = os.getenv("VST_CCXT_HTTPS_PROXY", "").strip()
        if explicit_proxy:
            parsed_proxy = urlsplit(explicit_proxy)
            if (
                parsed_proxy.scheme not in {"http", "https"}
                or not parsed_proxy.hostname
                or parsed_proxy.username is not None
                or parsed_proxy.password is not None
                or parsed_proxy.query
                or parsed_proxy.fragment
            ):
                raise ValueError("VST_CCXT_HTTPS_PROXY must be an http(s) proxy URL without embedded credentials, query, or fragment")
            if session is None or not isinstance(getattr(session, "proxies", None), dict):
                raise RuntimeError("CCXT session does not expose an explicit proxy mapping")
            session.proxies.update({"http": explicit_proxy, "https": explicit_proxy})
        self._public_market_lock = threading.Lock()
        self._public_markets_loaded = bool(getattr(self.client, "markets", None))
        # PAPER startup must remain deterministic and offline. Market metadata is loaded lazily
        # by real/data paths; never block the local control server on exchange discovery.
        if not self.paper:
            try:
                self.client.load_markets()
            except Exception:
                pass

    def prepare_public_markets(self, stop_event=None) -> bool:
        """Load public market metadata as a separate bounded step before collector requests.

        CCXT applies its timeout per HTTP request. Separating metadata discovery from
        fetch_ohlcv lets the collector observe cancellation before starting the candle
        request, rather than allowing one high-level call to chain two network requests.
        """
        if stop_event is not None and stop_event.is_set():
            return False
        with self._public_market_lock:
            if not self._public_markets_loaded:
                if stop_event is not None and stop_event.is_set():
                    return False
                self.client.load_markets()
                self._public_markets_loaded = True
        return stop_event is None or not stop_event.is_set()

    def fetch_balance(self) -> Dict[str, Any]:
        if self.paper:
            return {"free": {"USDT": 1000.0}, "total": {"USDT": 1000.0}}
        return self.client.fetch_balance()

    def free_quote_balance(self, quote: str = "USDT") -> float:
        balance = self.fetch_balance()
        free = balance.get("free", {})
        return float(free.get(quote, 0.0))

    def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int) -> List[List[float]]:
        return self.client.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)

    def fetch_ticker(self, symbol: str) -> Dict[str, Any]:
        return self.client.fetch_ticker(symbol)

    def fetch_spread_pct(self, symbol: str) -> float:
        book = self.client.fetch_order_book(symbol, limit=5)
        bids = book.get("bids", [])
        asks = book.get("asks", [])
        if not bids or not asks:
            return 1.0
        bid = float(bids[0][0])
        ask = float(asks[0][0])
        if bid <= 0:
            return 1.0
        return (ask - bid) / bid

    def market_buy_with_client_order_id(self, symbol: str, qty: float, client_order_id: str) -> Dict[str, Any]:
        if self.paper:
            return {"id": "paper-buy", "symbol": symbol, "side": "buy", "amount": qty, "clientOrderId": client_order_id}
        amount = float(self.client.amount_to_precision(symbol, qty))
        return self.client.create_order(symbol, "market", "buy", amount, None, {"clientOrderId": client_order_id})

    def market_sell_with_client_order_id(self, symbol: str, qty: float, client_order_id: str) -> Dict[str, Any]:
        if self.paper:
            return {"id": "paper-sell", "symbol": symbol, "side": "sell", "amount": qty, "clientOrderId": client_order_id}
        amount = float(self.client.amount_to_precision(symbol, qty))
        return self.client.create_order(symbol, "market", "sell", amount, None, {"clientOrderId": client_order_id})

    def market_buy(self, symbol: str, qty: float) -> Dict[str, Any]:
        if self.paper:
            return {"id": "paper-buy", "symbol": symbol, "side": "buy", "amount": qty}
        amount = float(self.client.amount_to_precision(symbol, qty))
        return self.client.create_market_buy_order(symbol, amount)

    def market_sell(self, symbol: str, qty: float) -> Dict[str, Any]:
        if self.paper:
            return {"id": "paper-sell", "symbol": symbol, "side": "sell", "amount": qty}
        amount = float(self.client.amount_to_precision(symbol, qty))
        return self.client.create_market_sell_order(symbol, amount)

    def fetch_open_orders(self, symbol: str | None = None) -> List[Dict[str, Any]]:
        if self.paper:
            return []
        return self.client.fetch_open_orders(symbol) if symbol else self.client.fetch_open_orders()

    def fetch_order_by_client_order_id(self, client_order_id: str, symbol: str) -> Dict[str, Any]:
        if self.paper:
            return {}
        if not self.client.has.get("fetchOrders"):
            raise NotImplementedError("exchange does not support historical order lookup")
        orders = self.client.fetch_orders(symbol)
        matches = [
            order for order in orders
            if str(order.get("clientOrderId") or order.get("client_order_id") or "").strip() == str(client_order_id).strip()
        ]
        if len(matches) != 1:
            raise LookupError(f"expected exactly one order for client_order_id={client_order_id}, found {len(matches)}")
        return matches[0]

    def fetch_order(self, order_id: str, symbol: str) -> Dict[str, Any]:
        if self.paper:
            return {"id": order_id, "symbol": symbol, "status": "closed", "filled": 0.0}
        return self.client.fetch_order(order_id, symbol)
