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
        self.request_calls = []

    def request(self, method, url, **kwargs):
        self.request_calls.append((method, url, dict(kwargs)))
        return {"ok": True}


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

    # Exercise the same requests boundary CCXT calls: CCXT explicitly supplies
    # verify=True in session.request(), which used to override session.verify.
    response = client.session.request("GET", "https://exchange.invalid/api", verify=True)
    assert response == {"ok": True}
    assert client.session.request_calls[-1][2]["verify"] == str(ca_bundle.resolve())


def test_real_ccxt_fetch_uses_custom_ca_for_controlled_https_server(monkeypatch, tmp_path):
    """A genuine CCXT fetch2 must complete TLS using only the configured private CA."""
    import shutil
    import subprocess
    import ssl
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    openssl = shutil.which("openssl")
    if not openssl:
        pytest.skip("OpenSSL executable is required to generate the ephemeral TLS test certificate")

    cert_path = tmp_path / "proxy-ca.pem"
    key_path = tmp_path / "proxy-key.pem"
    subprocess.run(
        [
            openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", str(key_path), "-out", str(cert_path), "-days", "1",
            "-subj", "/CN=127.0.0.1",
            "-addext", "subjectAltName=IP:127.0.0.1",
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = b'{"ok":true,"transport":"controlled-https"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    monkeypatch.setenv("VST_CCXT_CA_BUNDLE", str(cert_path))
    exchange = ccxt_module.ccxt.Exchange({"enableRateLimit": False})
    configure_ccxt_transport(exchange)

    try:
        # CCXT's real fetch() builds and sends the requests.Session call with
        # verify=self.verify and validateServerSsl=True, reproducing the override.
        response_text = exchange.fetch(
            f"https://127.0.0.1:{server.server_port}/probe",
            "GET",
            {},
            None,
        )
        import json
        result = json.loads(response_text)
        assert result == {"ok": True, "transport": "controlled-https"}
        assert exchange.session.trust_env is False
        assert exchange.session.verify == str(cert_path.resolve())
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
        exchange.close()
