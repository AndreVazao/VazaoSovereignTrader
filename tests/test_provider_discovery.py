from __future__ import annotations

import pytest

from PC_ENGINE.services import provider_discovery as module


class FakeExchange:
    constructed = []

    def __init__(self, config):
        self.config = config
        type(self).constructed.append(config)

    def describe(self):
        return {
            "name": "Example Venue",
            "version": "v3",
            "has": {
                "fetchTicker": True,
                "fetchOHLCV": True,
                "fetchOrderBook": True,
                "fetchTrades": "emulated",
                "fetchBalance": True,
                "createOrder": True,
                "fetchFundingRate": False,
            },
            "urls": {
                "api": {
                    "public": "https://api.example.com/v3?token=do-not-return",
                    "private": "https://api.example.com/private",
                    "bad_http": "http://insecure.example.com",
                    "loopback": "https://127.0.0.1/api",
                    "local": "https://localhost/api",
                    "credentialed": "https://user:pass@api.example.com",
                    "port": "https://api.example.com:8443",
                }
            },
        }


def setup_catalogue(monkeypatch):
    FakeExchange.constructed = []
    monkeypatch.setattr(module.ccxt, "exchanges", ["example", "example", "second"])
    monkeypatch.setattr(module.ccxt, "example", FakeExchange, raising=False)
    monkeypatch.setattr(module.ccxt, "second", FakeExchange, raising=False)


def test_discovery_is_metadata_only_and_does_not_register(monkeypatch):
    setup_catalogue(monkeypatch)
    result = module.discover_ccxt_providers()

    assert result["candidate_count"] == 2
    assert result["network_requests"] == 0
    assert result["authentication_attempted"] is False
    assert result["connectors_registered"] is False
    assert result["provider_api_methods_called"] is False
    assert result["local_ccxt_metadata_code_invoked"] is True
    assert result["third_party_plugin_code_executed"] is False
    assert result["execution_allowed"] is False
    assert all(item["owner_approved"] is False for item in result["candidates"])
    assert len(FakeExchange.constructed) == 2


def test_discovery_maps_only_known_public_metadata_methods(monkeypatch):
    setup_catalogue(monkeypatch)
    item = module.discover_ccxt_providers()["candidates"][0]

    assert item["supported_public_operations"] == ["ohlcv", "order_book", "ticker"]
    assert item["emulated_operations"] == ["trades"]
    assert "balance" not in item["supported_public_operations"]
    assert "create_order" not in item["supported_public_operations"]


def test_discovery_recognizes_native_derivatives_data_methods(monkeypatch):
    setup_catalogue(monkeypatch)

    class DerivativesExchange(FakeExchange):
        def describe(self):
            description = super().describe()
            description["has"]["fetchFundingRate"] = True
            description["has"]["fetchOpenInterest"] = True
            description["has"]["fetchFundingRates"] = "emulated"
            return description

    monkeypatch.setattr(module.ccxt, "example", DerivativesExchange, raising=False)
    item = module.discover_ccxt_providers()["candidates"][0]

    assert "funding_rate" in item["supported_public_operations"]
    assert "open_interest" in item["supported_public_operations"]
    assert "funding_rates" in item["emulated_operations"]
    assert "funding_rates" not in item["supported_public_operations"]


def test_api_urls_are_reduced_to_safe_https_origins(monkeypatch):
    setup_catalogue(monkeypatch)
    item = module.discover_ccxt_providers()["candidates"][0]

    assert item["https_api_origins"] == ["https://api.example.com"]
    assert all("token" not in origin and "private" not in origin for origin in item["https_api_origins"])


@pytest.mark.parametrize("value", [0, -1, 501, True, 1.5, "2", None])
def test_invalid_limits_fail_closed(monkeypatch, value):
    setup_catalogue(monkeypatch)
    with pytest.raises(module.ProviderDiscoveryError, match="invalid_discovery_limit"):
        module.discover_ccxt_providers(limit=value)


def test_bounded_discovery_marks_catalogue_truncated(monkeypatch):
    setup_catalogue(monkeypatch)
    result = module.discover_ccxt_providers(limit=1)

    assert result["candidate_count"] == 1
    assert result["truncated"] is True


def test_failed_exchange_metadata_is_sanitized(monkeypatch):
    class BrokenExchange:
        def __init__(self, config):
            pass

        def describe(self):
            raise RuntimeError("https://secret.example/private?key=secret")

    monkeypatch.setattr(module.ccxt, "exchanges", ["broken"])
    monkeypatch.setattr(module.ccxt, "broken", BrokenExchange, raising=False)

    result = module.discover_ccxt_providers()
    assert result["failed_candidates"] == [{"venue": "broken", "reason": "RuntimeError"}]
    assert "secret" not in str(result)


def test_non_https_and_non_global_addresses_are_never_returned():
    assert module._safe_api_origins({
        "a": "http://api.example.com",
        "b": "https://10.0.0.2/v1",
        "c": "https://[::1]/v1",
        "d": "https://service.internal/v1",
        "e": "https://api.example.org/v2",
    }) == ["https://api.example.org"]


def test_non_dictionary_catalogue_fails_closed(monkeypatch):
    monkeypatch.setattr(module.ccxt, "exchanges", "not-a-list")
    with pytest.raises(module.ProviderDiscoveryError, match="invalid_ccxt_exchange_catalog"):
        module.discover_ccxt_providers()


def test_mixed_type_catalogue_entries_do_not_abort_discovery(monkeypatch):
    monkeypatch.setattr(module.ccxt, "exchanges", ["example", 7, None, "second"])
    monkeypatch.setattr(module.ccxt, "example", FakeExchange, raising=False)
    monkeypatch.setattr(module.ccxt, "second", FakeExchange, raising=False)

    result = module.discover_ccxt_providers()

    assert result["candidate_count"] == 2
    assert {item["venue"] for item in result["candidates"]} == {"example", "second"}


def test_owner_supplied_documentation_is_recorded_without_fetching():
    result = module.inspect_official_documentation_candidates([
        {
            "provider_id": "newvenue",
            "name": "New Venue",
            "docs_url": "https://docs.newvenue.example/api/v2?token=must-not-be-kept",
        },
    ])

    assert result["candidate_count"] == 0
    assert result["network_requests"] == 0
    assert result["documents_fetched"] is False
    assert result["connectors_registered"] is False
    assert result["execution_allowed"] is False
    assert result["rejected_sources"] == [
        {"index": "0", "reason": "unsafe_documentation_url"}
    ]


def test_owner_supplied_documentation_candidate_stays_unverified():
    result = module.inspect_official_documentation_candidates([
        {
            "provider_id": "newvenue",
            "name": "New Venue",
            "docs_url": "https://docs.newvenue.example/api/v2",
        },
    ])

    candidate = result["candidates"][0]
    assert candidate["documentation_url"] == "https://docs.newvenue.example/api/v2"
    assert candidate["source_status"] == "OWNER_SUPPLIED_UNVERIFIED"
    assert candidate["domain_ownership_verified"] is False
    assert candidate["documentation_reviewed"] is False
    assert candidate["security_reviewed"] is False
    assert candidate["owner_approved"] is False
    assert candidate["adapter_prepared"] is False
    assert candidate["registered"] is False
    assert candidate["execution_allowed"] is False


@pytest.mark.parametrize("url", [
    "http://docs.example.com/api",
    "https://user:pass@docs.example.com/api",
    "https://docs.example.com/api?key=secret",
    "https://docs.example.com/api#section",
    "https://localhost/api",
    "https://192.168.1.10/api",
    "https://docs.example.com:8443/api",
    "https://docs.example.com:invalid/api",
])
def test_owner_supplied_documentation_rejects_unsafe_urls(url):
    result = module.inspect_official_documentation_candidates([
        {"provider_id": "venue", "name": "Venue", "docs_url": url},
    ])
    assert result["candidate_count"] == 0
    assert result["rejected_sources"][0]["reason"] == "unsafe_documentation_url"


def test_owner_supplied_documentation_rejects_duplicate_and_invalid_ids():
    result = module.inspect_official_documentation_candidates([
        {"provider_id": "venue", "name": "Venue", "docs_url": "https://docs.example.com"},
        {"provider_id": "VENUE", "name": "Duplicate", "docs_url": "https://docs2.example.com"},
        {"provider_id": "../bad", "name": "Bad", "docs_url": "https://bad.example.com"},
    ])

    assert result["candidate_count"] == 1
    assert [item["reason"] for item in result["rejected_sources"]] == [
        "duplicate_provider_id",
        "invalid_provider_id",
    ]


def test_owner_supplied_documentation_limits_fail_closed():
    with pytest.raises(module.ProviderDiscoveryError, match="invalid_documentation_limit"):
        module.inspect_official_documentation_candidates([], limit=True)
    with pytest.raises(module.ProviderDiscoveryError, match="invalid_documentation_sources"):
        module.inspect_official_documentation_candidates("https://docs.example.com")
