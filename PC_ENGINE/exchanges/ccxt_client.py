from __future__ import annotations

import os
import re
import ssl
import threading
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import quote, urlsplit

import ccxt

from .base import ExchangeClient


def redact_transport_secrets(value: object) -> str:
    """Remove proxy URL userinfo from any diagnostic text."""
    return re.sub(r"(?i)(https?://)[^\s/@]+@", r"\1[redacted]@", str(value))


def configure_ccxt_transport(client):
    """Configure an explicit CCXT proxy and optional private CA without ambient env trust."""
    session = getattr(client, "session", None)
    explicit_proxy = os.getenv("VST_CCXT_HTTPS_PROXY", "").strip()
    username = os.getenv("VST_CCXT_HTTPS_PROXY_USERNAME", "")
    password = os.getenv("VST_CCXT_HTTPS_PROXY_PASSWORD", "")
    ca_bundle = os.getenv("VST_CCXT_CA_BUNDLE", "").strip()
    if session is None or not hasattr(session, "trust_env"):
        if explicit_proxy or username or password or ca_bundle:
            raise RuntimeError("CCXT requests session is unavailable for explicit transport configuration")
        return client
    session.trust_env = False
    if bool(username) != bool(password):
        raise ValueError("proxy authentication requires both VST_CCXT_HTTPS_PROXY_USERNAME and VST_CCXT_HTTPS_PROXY_PASSWORD")
    if (username or password) and not explicit_proxy:
        raise ValueError("proxy authentication credentials require VST_CCXT_HTTPS_PROXY")
    if explicit_proxy:
        try:
            parsed_proxy = urlsplit(explicit_proxy)
            valid_proxy = (
                parsed_proxy.scheme in {"http", "https"}
                and bool(parsed_proxy.hostname)
                and parsed_proxy.username is None
                and parsed_proxy.password is None
                and not parsed_proxy.query
                and not parsed_proxy.fragment
            )
            if parsed_proxy.port is not None and not (1 <= parsed_proxy.port <= 65535):
                valid_proxy = False
        except ValueError:
            valid_proxy = False
        if not valid_proxy:
            raise ValueError("VST_CCXT_HTTPS_PROXY must be a valid http(s) proxy URL without embedded credentials, query, or fragment")
        if not isinstance(getattr(session, "proxies", None), dict):
            raise RuntimeError("CCXT session does not expose an explicit proxy mapping")
        proxy_url = explicit_proxy
        if username:
            authority = parsed_proxy.hostname
            if ":" in authority and not authority.startswith("["):
                authority = f"[{authority}]"
            if parsed_proxy.port is not None:
                authority = f"{authority}:{parsed_proxy.port}"
            proxy_url = f"{parsed_proxy.scheme}://{quote(username, safe='')}:{quote(password, safe='')}@{authority}"
        session.proxies.update({"http": proxy_url, "https": proxy_url})

    if ca_bundle:
        ca_path = Path(ca_bundle).expanduser()
        try:
            resolved_ca = ca_path.resolve(strict=True)
            if not resolved_ca.is_file():
                raise ValueError("CA bundle path is not a regular file")
            with resolved_ca.open("rb") as handle:
                if not handle.read(1):
                    raise ValueError("CA bundle file is empty")
            # Parse the supplied CA file now so a malformed bundle is rejected
            # during startup, not surfaced later as an opaque exchange TLS error.
            ssl.create_default_context(cafile=str(resolved_ca))
        except (OSError, RuntimeError, ValueError, ssl.SSLError) as exc:
            raise ValueError(f"VST_CCXT_CA_BUNDLE is not a readable CA bundle file ({type(exc).__name__})") from None
        # CCXT passes verify=self.verify and validateServerSsl=True on every
        # request. That explicit True overrides session.verify, so install a
        # per-session request shim that pins the validated CA bundle at the
        # actual requests boundary. Never disable verification and never trust
        # ambient proxy/netrc settings.
        ca_path = str(resolved_ca)
        session.verify = ca_path
        if not getattr(session, "_vst_ca_request_installed", False):
            original_request = session.request

            session._vst_ca_bundle = ca_path

            def _request_with_vst_ca(method, url, **kwargs):
                kwargs["verify"] = session._vst_ca_bundle
                return original_request(method, url, **kwargs)

            session.request = _request_with_vst_ca
            session._vst_ca_request_installed = True
        else:
            session._vst_ca_bundle = ca_path
    return client

class CcxtExchangeClient(ExchangeClient):
    def __init__(
        self,
        name: str,
        key_env: str,
        private_env: str,
        paper: bool = True,
        timeout_ms: int = 8000,
        client=None,
        client_lock=None,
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
        self.client = configure_ccxt_transport(client if client is not None else exchange_cls(params))
        self._public_market_lock = client_lock if client_lock is not None else threading.Lock()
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
                try:
                    self.client.load_markets()
                except Exception as exc:
                    raise RuntimeError(redact_transport_secrets(f"{type(exc).__name__}: {exc}")) from None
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
        try:
            return self.client.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        except Exception as exc:
            raise RuntimeError(redact_transport_secrets(f"{type(exc).__name__}: {exc}")) from None

    def fetch_ticker(self, symbol: str) -> Dict[str, Any]:
        try:
            return self.client.fetch_ticker(symbol)
        except Exception as exc:
            raise RuntimeError(redact_transport_secrets(f"{type(exc).__name__}: {exc}")) from None

    def fetch_spread_pct(self, symbol: str) -> float:
        try:
            book = self.client.fetch_order_book(symbol, limit=5)
        except Exception as exc:
            raise RuntimeError(redact_transport_secrets(f"{type(exc).__name__}: {exc}")) from None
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
