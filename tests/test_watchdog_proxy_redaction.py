from __future__ import annotations

from PC_ENGINE.services.watchdog import Watchdog


class ProxyFailureExchange:
    def fetch_ticker(self, _symbol):
        raise RuntimeError("proxy tunnel failed at https://paper-user:top-secret@proxy.example:8443")


def test_watchdog_redacts_authenticated_proxy_url_from_diagnostics():
    status = Watchdog().check_exchange(ProxyFailureExchange(), "BTC/USDT")

    assert status.ok is False
    assert "top-secret" not in status.reason
    assert "paper-user" not in status.reason
    assert "[redacted]@" in status.reason
