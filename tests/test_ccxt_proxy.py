from __future__ import annotations

import pytest

import PC_ENGINE.exchanges.ccxt_client as ccxt_module
from PC_ENGINE.exchanges.ccxt_client import CcxtExchangeClient


class FakeSession:
    def __init__(self):
        self.trust_env = True
        self.proxies = {}


class FakeCcxtExchange:
    def __init__(self, _params):
        self.session = FakeSession()
        self.markets = {}

    def close(self):
        return None


def test_explicit_proxy_is_used_without_enabling_ambient_proxy_or_netrc(monkeypatch):
    client = FakeCcxtExchange({})
    monkeypatch.setattr(ccxt_module.ccxt, "binance", lambda _params: client, raising=False)
    monkeypatch.setenv("HTTPS_PROXY", "http://ambient-proxy.invalid:3128")
    monkeypatch.setenv("VST_CCXT_HTTPS_PROXY", "http://127.0.0.1:8080")
    CcxtExchangeClient("binance", "", "", paper=True)
    assert client.session.trust_env is False
    assert client.session.proxies == {
        "http": "http://127.0.0.1:8080",
        "https": "http://127.0.0.1:8080",
    }


@pytest.mark.parametrize("proxy", [
    "http://user:secret@127.0.0.1:8080",
    "file:///tmp/proxy",
    "http://127.0.0.1:8080?token=secret",
])
def test_explicit_proxy_rejects_credentials_and_unsafe_urls(monkeypatch, proxy):
    client = FakeCcxtExchange({})
    monkeypatch.setattr(ccxt_module.ccxt, "binance", lambda _params: client, raising=False)
    monkeypatch.setenv("VST_CCXT_HTTPS_PROXY", proxy)
    with pytest.raises(ValueError, match="without embedded credentials"):
        CcxtExchangeClient("binance", "", "", paper=True)



def test_market_radar_clients_use_the_same_explicit_proxy(monkeypatch, tmp_path):
    from PC_ENGINE.radar.market_radar import MarketRadar

    client = FakeCcxtExchange({})
    monkeypatch.setattr(ccxt_module.ccxt, "binance", lambda _params: client, raising=False)
    monkeypatch.setenv("VST_CCXT_HTTPS_PROXY", "https://127.0.0.1:8443")

    radar = MarketRadar(exchanges=["binance"], symbols=["BTC/USDT"], data_dir=tmp_path)

    assert client.session.trust_env is False
    assert client.session.proxies == {
        "http": "https://127.0.0.1:8443",
        "https": "https://127.0.0.1:8443",
    }
    radar.close()
