"""Authenticated, strict v1 connector runtime trust-bundle prototype.

The root public key and monotonic generation must come from an independently
protected installer/OS trust boundary. This module does not provision roots,
persist counters, or enable connector execution.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any, Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from PC_ENGINE.core.canonical_json import canonicalize_json


class RuntimeTrustBundleError(ValueError):
    """Raised when a trust bundle or its detached root signature is invalid."""


_SCHEMA = "vst.runtime-trust.v1"
_DOMAIN = b"VST-CONNECTOR-RUNTIME-TRUST-BUNDLE\x00v1\x00"
_FINGERPRINT = re.compile(r"^[0-9a-f]{64}$")
_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")


def _fail(reason: str) -> None:
    raise RuntimeTrustBundleError(reason)


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            _fail("runtime_trust_bundle_duplicate_json_key")
        result[key] = value
    return result


def _timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not _TIMESTAMP.fullmatch(value):
        _fail(f"runtime_trust_bundle_{field}_invalid")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        _fail(f"runtime_trust_bundle_{field}_invalid")
    if parsed.tzinfo != timezone.utc:
        _fail(f"runtime_trust_bundle_{field}_invalid")
    return parsed


def runtime_trust_key_id(raw_public_key: bytes) -> str:
    if not isinstance(raw_public_key, bytes) or len(raw_public_key) != 32:
        _fail("runtime_trust_bundle_public_key_invalid")
    return hashlib.sha256(raw_public_key).hexdigest()


def _validate_document(document: Any, *, now: datetime) -> dict[str, Any]:
    expected = {"generation", "issued_at", "keys", "revoked_key_ids", "schema"}
    if not isinstance(document, dict) or set(document) != expected:
        _fail("runtime_trust_bundle_document_invalid")
    generation = document["generation"]
    if type(generation) is not int or generation < 1:
        _fail("runtime_trust_bundle_generation_invalid")
    if document["schema"] != _SCHEMA:
        _fail("runtime_trust_bundle_schema_invalid")
    issued_at = _timestamp(document["issued_at"], "issued_at")
    if issued_at > now:
        _fail("runtime_trust_bundle_issued_in_future")
    keys = document["keys"]
    revoked = document["revoked_key_ids"]
    if not isinstance(keys, list) or not keys:
        _fail("runtime_trust_bundle_keys_invalid")
    if not isinstance(revoked, list):
        _fail("runtime_trust_bundle_revocations_invalid")

    if any(not isinstance(item, str) or not _FINGERPRINT.fullmatch(item) for item in revoked):
        _fail("runtime_trust_bundle_revocation_id_invalid")
    if revoked != sorted(set(revoked)):
        _fail("runtime_trust_bundle_revocations_not_canonical")
    revoked_set = set(revoked)

    normalized_keys: list[dict[str, Any]] = []
    previous_id: str | None = None
    seen: set[str] = set()
    for item in keys:
        if not isinstance(item, dict) or set(item) != {
            "algorithm", "key_id", "not_after", "not_before", "public_key", "status"
        }:
            _fail("runtime_trust_bundle_key_record_invalid")
        key_id = item["key_id"]
        if not isinstance(key_id, str) or not _FINGERPRINT.fullmatch(key_id):
            _fail("runtime_trust_bundle_key_id_invalid")
        if key_id in seen or (previous_id is not None and key_id <= previous_id):
            _fail("runtime_trust_bundle_keys_not_canonical")
        seen.add(key_id)
        previous_id = key_id
        if item["algorithm"] != "Ed25519":
            _fail("runtime_trust_bundle_algorithm_invalid")
        if not isinstance(item["status"], str) or item["status"] not in {"active", "retired"}:
            _fail("runtime_trust_bundle_key_status_invalid")
        if not isinstance(item["public_key"], str):
            _fail("runtime_trust_bundle_public_key_invalid")
        try:
            raw_key = base64.b64decode(item["public_key"], validate=True)
        except (ValueError, TypeError):
            _fail("runtime_trust_bundle_public_key_invalid")
        if base64.b64encode(raw_key).decode("ascii") != item["public_key"] or len(raw_key) != 32:
            _fail("runtime_trust_bundle_public_key_invalid")
        if runtime_trust_key_id(raw_key) != key_id:
            _fail("runtime_trust_bundle_key_fingerprint_mismatch")
        not_before = _timestamp(item["not_before"], "not_before")
        not_after = _timestamp(item["not_after"], "not_after")
        if not_before >= not_after:
            _fail("runtime_trust_bundle_key_validity_invalid")
        if key_id in revoked_set and item["status"] == "active":
            _fail("runtime_trust_bundle_revoked_key_active")
        if item["status"] == "active" and not (not_before <= now <= not_after):
            _fail("runtime_trust_bundle_active_key_outside_validity")
        normalized_keys.append(dict(item))

    return {
        "generation": generation,
        "issued_at": document["issued_at"],
        "keys": normalized_keys,
        "revoked_key_ids": list(revoked),
        "schema": _SCHEMA,
    }


def sign_runtime_trust_bundle(
    document: Mapping[str, Any],
    *,
    root_signing_key: Ed25519PrivateKey,
) -> dict[str, str]:
    """Create detached signature metadata; intended for offline test/release tooling."""
    if not isinstance(root_signing_key, Ed25519PrivateKey):
        _fail("runtime_trust_bundle_root_signing_key_invalid")
    root_public = root_signing_key.public_key().public_bytes_raw()
    root_id = runtime_trust_key_id(root_public)
    candidate = dict(document)
    issued_at = _timestamp(candidate.get("issued_at"), "issued_at")
    # Signing validates the document at its declared issue instant; verification
    # separately enforces that the issue instant is not in the verifier's future.
    validated = _validate_document(candidate, now=issued_at)
    signature = root_signing_key.sign(_DOMAIN + root_id.encode("ascii") + b"\x00" + canonicalize_json(validated))
    return {
        "root_key_id": root_id,
        "signature": base64.b64encode(signature).decode("ascii"),
    }


def verify_runtime_trust_bundle(
    document: Mapping[str, Any] | bytes | str,
    detached_signature: Mapping[str, str],
    *,
    trusted_root_public_key: bytes,
    expected_root_key_id: str,
    minimum_generation: int,
    previously_revoked_key_ids: frozenset[str] = frozenset(),
    now: datetime | None = None,
) -> dict[str, Any]:
    """Verify root authentication, schema, monotonic generation and revocation.

    The caller MUST obtain the root key and generation counter from an
    administrator/OS-protected source. Passing caller-controlled values makes
    this function a parser, not a production trust boundary.
    """
    if not isinstance(trusted_root_public_key, bytes) or len(trusted_root_public_key) != 32:
        _fail("runtime_trust_bundle_root_key_invalid")
    actual_root_id = runtime_trust_key_id(trusted_root_public_key)
    if actual_root_id != expected_root_key_id:
        _fail("runtime_trust_bundle_root_key_mismatch")
    if type(minimum_generation) is not int or minimum_generation < 1:
        _fail("runtime_trust_bundle_minimum_generation_invalid")
    if not isinstance(detached_signature, Mapping) or set(detached_signature) != {"root_key_id", "signature"}:
        _fail("runtime_trust_bundle_detached_signature_invalid")
    if detached_signature["root_key_id"] != actual_root_id:
        _fail("runtime_trust_bundle_root_signer_untrusted")

    if isinstance(document, bytes):
        raw = document
    elif isinstance(document, str):
        raw = document.encode("utf-8")
    elif isinstance(document, Mapping):
        raw = canonicalize_json(dict(document))
    else:
        _fail("runtime_trust_bundle_format_invalid")
    if len(raw) > 1024 * 1024:
        _fail("runtime_trust_bundle_too_large")
    try:
        parsed = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    except RuntimeTrustBundleError:
        raise
    except (UnicodeError, json.JSONDecodeError):
        _fail("runtime_trust_bundle_json_invalid")
    if not isinstance(parsed, dict) or canonicalize_json(parsed) != raw:
        _fail("runtime_trust_bundle_not_canonical")

    current_time = now or datetime.now(timezone.utc)
    if current_time.tzinfo is None or current_time.utcoffset() is None:
        _fail("runtime_trust_bundle_clock_invalid")
    current_time = current_time.astimezone(timezone.utc)
    validated = _validate_document(parsed, now=current_time)
    if validated["generation"] < minimum_generation:
        _fail("runtime_trust_bundle_rollback_detected")
    revoked = set(validated["revoked_key_ids"])
    if not set(previously_revoked_key_ids).issubset(revoked):
        _fail("runtime_trust_bundle_revocation_rollback")

    try:
        signature = base64.b64decode(detached_signature["signature"], validate=True)
        if base64.b64encode(signature).decode("ascii") != detached_signature["signature"]:
            _fail("runtime_trust_bundle_signature_encoding_invalid")
        Ed25519PublicKey.from_public_bytes(trusted_root_public_key).verify(
            signature,
            _DOMAIN + actual_root_id.encode("ascii") + b"\x00" + canonicalize_json(validated),
        )
    except RuntimeTrustBundleError:
        raise
    except (InvalidSignature, ValueError, TypeError):
        _fail("runtime_trust_bundle_root_signature_invalid")
    return validated
