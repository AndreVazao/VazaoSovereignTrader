from __future__ import annotations

import pytest
import ssl
from pathlib import Path

import PC_ENGINE.exchanges.ccxt_client as ccxt_module
from PC_ENGINE.exchanges.ccxt_client import CcxtExchangeClient, configure_ccxt_transport


@pytest.fixture(autouse=True)
def clear_vst_proxy_environment(monkeypatch):
    for name in (
        "VST_CCXT_HTTPS_PROXY",
        "VST_CCXT_HTTPS_PROXY_USERNAME",
        "VST_CCXT_HTTPS_PROXY_PASSWORD",
        "VST_CCXT_CA_BUNDLE",
    ):
        monkeypatch.delenv(name, raising=False)


class FakeSession:
    def __init__(self):
        self.trust_env = True
        self.proxies = {}
        self.verify = True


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



def test_explicit_proxy_authentication_uses_separate_secret_environment(monkeypatch):
    client = FakeCcxtExchange({})
    monkeypatch.setenv("VST_CCXT_HTTPS_PROXY", "http://127.0.0.1:8080")
    monkeypatch.setenv("VST_CCXT_HTTPS_PROXY_USERNAME", "paper user")
    monkeypatch.setenv("VST_CCXT_HTTPS_PROXY_PASSWORD", "p@ss/word")
    configure_ccxt_transport(client)

    assert client.session.trust_env is False
    assert client.session.proxies["https"] == "http://paper%20user:p%40ss%2Fword@127.0.0.1:8080"
    assert "p@ss/word" not in repr(client.session.proxies)


def test_explicit_proxy_auth_requires_both_credentials(monkeypatch):
    client = FakeCcxtExchange({})
    monkeypatch.setenv("VST_CCXT_HTTPS_PROXY", "http://127.0.0.1:8080")
    monkeypatch.setenv("VST_CCXT_HTTPS_PROXY_USERNAME", "paper-user")
    monkeypatch.delenv("VST_CCXT_HTTPS_PROXY_PASSWORD", raising=False)

    with pytest.raises(ValueError, match="requires both"):
        configure_ccxt_transport(client)


def test_custom_ca_bundle_keeps_tls_verification_enabled(monkeypatch, tmp_path):
    client = FakeCcxtExchange({})
    ca_bundle = tmp_path / "private-proxy-ca.pem"
    default_ca = Path(ssl.get_default_verify_paths().cafile)
    ca_bundle.write_bytes(default_ca.read_bytes())
    monkeypatch.setenv("VST_CCXT_HTTPS_PROXY", "https://127.0.0.1:8443")
    monkeypatch.setenv("VST_CCXT_CA_BUNDLE", str(ca_bundle))

    configure_ccxt_transport(client)

    assert client.session.trust_env is False
    assert client.session.verify == str(ca_bundle.resolve())
    assert client.session.verify is not False


def test_invalid_custom_ca_bundle_fails_with_sanitized_diagnostic(monkeypatch, tmp_path):
    client = FakeCcxtExchange({})
    monkeypatch.setenv("VST_CCXT_CA_BUNDLE", str(tmp_path / "missing-ca.pem"))

    with pytest.raises(ValueError, match="not a readable CA bundle file") as error:
        configure_ccxt_transport(client)

    assert str(tmp_path) not in str(error.value)



def test_proxy_credentials_without_proxy_url_are_rejected(monkeypatch):
    client = FakeCcxtExchange({})
    monkeypatch.delenv("VST_CCXT_HTTPS_PROXY", raising=False)
    monkeypatch.setenv("VST_CCXT_HTTPS_PROXY_USERNAME", "paper-user")
    monkeypatch.setenv("VST_CCXT_HTTPS_PROXY_PASSWORD", "secret")

    with pytest.raises(ValueError, match="require VST_CCXT_HTTPS_PROXY"):
        configure_ccxt_transport(client)
