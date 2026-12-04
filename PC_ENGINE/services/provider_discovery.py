from __future__ import annotations

"""Metadata-only discovery of installed CCXT venues.

This module does not perform HTTP requests, authenticate, install packages, register
connectors, or execute provider adapter operations. It inspects the trusted, already
installed CCXT package and returns candidates for human/API review.
"""

import ipaddress
import re
from typing import Any
from urllib.parse import urlsplit

import ccxt


_MAX_VENUES = 500
_MAX_URLS_PER_VENUE = 24
_VENUE_ID = re.compile(r"^[a-z0-9_]{2,64}$")
_DISCOVERABLE_METHODS = {
    "fetchTicker": "ticker",
    "fetchTickers": "tickers",
    "fetchOHLCV": "ohlcv",
    "fetchOrderBook": "order_book",
    "fetchTrades": "trades",
    "fetchFundingRate": "funding_rate",
    "fetchFundingRates": "funding_rates",
    "fetchOpenInterest": "open_interest",
    "fetchOpenInterestHistory": "open_interest_history",
    "fetchLiquidations": "liquidations",
    "fetchMarkPrice": "mark_price",
    "fetchMarkPrices": "mark_prices",
    "fetchOption": "option",
    "fetchOptions": "options",
    "fetchCurrencies": "currencies",
    "fetchMarkets": "markets",
}


class ProviderDiscoveryError(ValueError):
    """Raised when discovery input or its configured bounds are invalid."""


def _safe_api_origins(value: object) -> list[str]:
    """Extract HTTPS origins only; never return URL paths, queries or credentials."""
    candidates: list[str] = []
    if isinstance(value, str):
        candidates.append(value)
    elif isinstance(value, dict):
        for item in value.values():
            candidates.extend(_safe_api_origins(item))
    elif isinstance(value, (list, tuple)):
        for item in value:
            candidates.extend(_safe_api_origins(item))

    origins: set[str] = set()
    for candidate in candidates[:_MAX_URLS_PER_VENUE * 4]:
        if not isinstance(candidate, str) or len(candidate) > 2048:
            continue
        try:
            parsed = urlsplit(candidate)
            if parsed.scheme.lower() != "https" or not parsed.hostname:
                continue
            if parsed.username is not None or parsed.password is not None:
                continue
            host = parsed.hostname.rstrip(".").lower()
            if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
                continue
            try:
                address = ipaddress.ip_address(host)
            except ValueError:
                address = None
            if address is not None and not address.is_global:
                continue
            if not re.fullmatch(r"[a-z0-9.-]{1,253}", host):
                continue
            port = parsed.port
            if port not in (None, 443):
                continue
            origins.add(f"https://{host}")
        except (ValueError, TypeError):
            continue
    return sorted(origins)[:_MAX_URLS_PER_VENUE]


def _supported_methods(has_map: object) -> tuple[list[str], list[str]]:
    if not isinstance(has_map, dict):
        return [], []
    supported: list[str] = []
    emulated: list[str] = []
    for method, operation in _DISCOVERABLE_METHODS.items():
        value = has_map.get(method)
        if value is True:
            supported.append(operation)
        elif isinstance(value, str) and value.lower() == "emulated":
            emulated.append(operation)
    return sorted(supported), sorted(emulated)


def discover_ccxt_providers(*, limit: int = _MAX_VENUES) -> dict[str, Any]:
    """Enumerate installed CCXT venue metadata without network or authentication.

    Results are candidates only. A venue's presence or advertised method is not a
    security review, owner grant, provider verification, or production activation.
    """
    if type(limit) is not int or not 1 <= limit <= _MAX_VENUES:
        raise ProviderDiscoveryError("invalid_discovery_limit")

    raw_venues = getattr(ccxt, "exchanges", ())
    if not isinstance(raw_venues, (list, tuple)):
        raise ProviderDiscoveryError("invalid_ccxt_exchange_catalog")

    # Filter before sorting: malformed mixed-type catalogue entries must not
    # trigger Python's cross-type comparison error or abort valid discovery.
    venue_names = sorted(item for item in raw_venues if isinstance(item, str))
    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()
    failures: list[dict[str, str]] = []

    for raw_venue in venue_names:
        if len(candidates) >= limit:
            break
        venue = raw_venue.strip().lower()
        if venue in seen:
            continue
        seen.add(venue)
        if not _VENUE_ID.fullmatch(venue):
            failures.append({"venue": venue[:64], "reason": "invalid_venue_id"})
            continue

        exchange_type = getattr(ccxt, venue, None)
        if exchange_type is None:
            failures.append({"venue": venue, "reason": "class_unavailable"})
            continue

        try:
            # CCXT constructors/describe() are local metadata operations. No
            # load_markets(), fetch_*(), authentication or network call is made.
            exchange = exchange_type({
                "enableRateLimit": True,
                "timeout": 5_000,
            })
            description = exchange.describe()
            if not isinstance(description, dict):
                raise TypeError("invalid_description")
            has = description.get("has", getattr(exchange, "has", {}))
            supported, emulated = _supported_methods(has)
            urls = _safe_api_origins(description.get("urls", {}).get("api", {}))
            candidates.append({
                "provider_id": f"ccxt.{venue}",
                "venue": venue,
                "display_name": str(description.get("name") or venue)[:120],
                "api_version": str(description.get("version") or "")[:80],
                "supported_public_operations": supported,
                "emulated_operations": emulated,
                "https_api_origins": urls,
                "candidate_status": "DISCOVERED_UNREVIEWED",
                "security_reviewed": False,
                "owner_approved": False,
                "registered": False,
                "execution_allowed": False,
            })
        except Exception as exc:
            # Do not expose exception strings, URLs, request data or environment.
            failures.append({"venue": venue, "reason": type(exc).__name__})

    return {
        "schema_version": 1,
        "catalogue": "installed_ccxt",
        "discovery_mode": "metadata_only",
        "candidate_count": len(candidates),
        "candidates": candidates,
        "failed_candidates": failures[:_MAX_VENUES],
        "network_requests": 0,
        "authentication_attempted": False,
        "packages_installed": False,
        "connectors_registered": False,
        "provider_api_methods_called": False,
        "local_ccxt_metadata_code_invoked": True,
        "third_party_plugin_code_executed": False,
        "execution_allowed": False,
        "approval_required": True,
        "truncated": (
            len(candidates) >= limit
            and any(
                _VENUE_ID.fullmatch(item.strip().lower())
                and item.strip().lower() not in seen
                for item in venue_names
            )
        ),
    }


_DOC_PROVIDER_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{1,95}$")


def inspect_official_documentation_candidates(
    sources: object,
    *,
    limit: int = 100,
) -> dict[str, Any]:
    """Validate owner-supplied documentation references without fetching them.

    A syntactically valid HTTPS URL is not proof of provider ownership or official
    status. Every result remains unverified and cannot create or activate an adapter.
    """
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ProviderDiscoveryError("invalid_documentation_limit")
    if not isinstance(sources, (list, tuple)):
        raise ProviderDiscoveryError("invalid_documentation_sources")
    candidates: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    seen: set[str] = set()

    for index, item in enumerate(sources[:limit]):
        if not isinstance(item, dict):
            rejected.append({"index": str(index), "reason": "invalid_source_record"})
            continue
        provider_id = item.get("provider_id")
        name = item.get("name")
        docs_url = item.get("docs_url")
        if not isinstance(provider_id, str):
            rejected.append({"index": str(index), "reason": "invalid_provider_id"})
            continue
        normalized_id = provider_id.strip().lower()
        if not _DOC_PROVIDER_ID.fullmatch(normalized_id):
            rejected.append({"index": str(index), "reason": "invalid_provider_id"})
            continue
        if normalized_id in seen:
            rejected.append({"index": str(index), "reason": "duplicate_provider_id"})
            continue
        if not isinstance(name, str) or not name.strip() or len(name) > 120:
            rejected.append({"index": str(index), "reason": "invalid_provider_name"})
            continue
        if not isinstance(docs_url, str) or len(docs_url) > 2048:
            rejected.append({"index": str(index), "reason": "invalid_documentation_url"})
            continue
        try:
            parsed = urlsplit(docs_url.strip())
            host = (parsed.hostname or "").rstrip(".").lower()
            if (
                parsed.scheme.lower() != "https"
                or not host
                or parsed.username is not None
                or parsed.password is not None
                or parsed.query
                or parsed.fragment
                or parsed.port not in (None, 443)
                or host == "localhost"
                or host.endswith((".localhost", ".local", ".internal"))
                or not re.fullmatch(r"[a-z0-9.-]{1,253}", host)
            ):
                raise ValueError("unsafe_url")
            try:
                address = ipaddress.ip_address(host)
            except ValueError:
                address = None
            if address is not None and not address.is_global:
                raise ValueError("unsafe_address")
            path = parsed.path or "/"
            if len(path) > 1024:
                raise ValueError("path_too_long")
        except (ValueError, TypeError):
            rejected.append({"index": str(index), "reason": "unsafe_documentation_url"})
            continue
        seen.add(normalized_id)
        candidates.append({
            "provider_id": normalized_id,
            "name": name.strip(),
            "documentation_url": f"https://{host}{path}",
            "source_status": "OWNER_SUPPLIED_UNVERIFIED",
            "domain_ownership_verified": False,
            "documentation_reviewed": False,
            "security_reviewed": False,
            "owner_approved": False,
            "adapter_prepared": False,
            "registered": False,
            "execution_allowed": False,
        })

    return {
        "schema_version": 1,
        "catalogue": "owner_supplied_documentation",
        "discovery_mode": "metadata_only",
        "candidate_count": len(candidates),
        "candidates": candidates,
        "rejected_sources": rejected[:100],
        "network_requests": 0,
        "authentication_attempted": False,
        "documents_fetched": False,
        "connectors_registered": False,
        "execution_allowed": False,
        "approval_required": True,
        "truncated": len(sources) > limit,
    }
