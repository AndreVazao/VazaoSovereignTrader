from __future__ import annotations

import base64
import json
from datetime import datetime, timezone

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from PC_ENGINE.core.connector_runtime_trust_bundle import (
    RuntimeTrustBundleError,
    runtime_trust_key_id,
    sign_runtime_trust_bundle,
    verify_runtime_trust_bundle,
)


NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def trust_material():
    root = Ed25519PrivateKey.generate()
    root_public = root.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    leaf = Ed25519PrivateKey.generate().public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    leaf_id = runtime_trust_key_id(leaf)
    document = {
        "generation": 4,
        "issued_at": "2026-12-02T11:00:00Z",
        "keys": [{
            "algorithm": "Ed25519",
            "key_id": leaf_id,
            "not_after": "2030-01-01T00:00:00Z",
            "not_before": "2025-01-01T00:00:00Z",
            "public_key": base64.b64encode(leaf).decode("ascii"),
            "status": "active",
        }],
        "revoked_key_ids": [],
        "schema": "vst.runtime-trust.v1",
    }
    signature = sign_runtime_trust_bundle(document, root_signing_key=root)
    return root, root_public, document, signature, leaf_id


def _verify(material, document=None, signature=None, **overrides):
    root, root_public, original, original_signature, _ = material
    args = {
        "trusted_root_public_key": root_public,
        "expected_root_key_id": runtime_trust_key_id(root_public),
        "minimum_generation": 4,
        "now": NOW,
    }
    args.update(overrides)
    return verify_runtime_trust_bundle(
        original if document is None else document,
        original_signature if signature is None else signature,
        **args,
    )


def test_trust_bundle_verifies_detached_root_signature_and_key_fingerprint(trust_material):
    result = _verify(trust_material)
    assert result["generation"] == 4
    assert result["schema"] == "vst.runtime-trust.v1"
    assert result["keys"][0]["key_id"] == trust_material[4]


def test_trust_bundle_rejects_generation_rollback(trust_material):
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_rollback_detected"):
        _verify(trust_material, minimum_generation=5)


def test_trust_bundle_rejects_revocation_rollback(trust_material):
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_revocation_rollback"):
        _verify(trust_material, previously_revoked_key_ids=frozenset({"a" * 64}))


def test_trust_bundle_rejects_untrusted_root_key(trust_material):
    other = Ed25519PrivateKey.generate().public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_root_key_mismatch"):
        _verify(trust_material, trusted_root_public_key=other)


def test_trust_bundle_rejects_signature_tampering(trust_material):
    signature = dict(trust_material[3])
    signature["signature"] = base64.b64encode(b"\\x00" * 64).decode("ascii")
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_root_signature_invalid"):
        _verify(trust_material, signature=signature)


def test_trust_bundle_rejects_duplicate_json_keys(trust_material):
    document = json.dumps(trust_material[2], separators=(",", ":"))
    duplicate = document[:-1] + ',"generation":4}'
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_duplicate_json_key"):
        _verify(trust_material, document=duplicate)


def test_trust_bundle_rejects_noncanonical_json(trust_material):
    document = json.dumps(trust_material[2], indent=2)
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_not_canonical"):
        _verify(trust_material, document=document)


@pytest.mark.parametrize("generation", [True, 0, -1, "4"])
def test_trust_bundle_rejects_invalid_generation(trust_material, generation):
    document = dict(trust_material[2])
    document["generation"] = generation
    signature = sign_runtime_trust_bundle(document, root_signing_key=trust_material[0])
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_generation_invalid"):
        _verify(trust_material, document=document, signature=signature)


def test_trust_bundle_rejects_key_fingerprint_mismatch(trust_material):
    document = dict(trust_material[2])
    document["keys"] = [dict(document["keys"][0], key_id="0" * 64)]
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_key_fingerprint_mismatch"):
        sign_runtime_trust_bundle(document, root_signing_key=trust_material[0])


def test_trust_bundle_rejects_revoked_active_key(trust_material):
    document = dict(trust_material[2])
    document["revoked_key_ids"] = [trust_material[4]]
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_revoked_key_active"):
        sign_runtime_trust_bundle(document, root_signing_key=trust_material[0])


def test_trust_bundle_accepts_retired_revoked_key_and_preserves_revocation(trust_material):
    document = dict(trust_material[2])
    document["generation"] = 5
    document["revoked_key_ids"] = [trust_material[4]]
    document["keys"] = [dict(document["keys"][0], status="retired")]
    signature = sign_runtime_trust_bundle(document, root_signing_key=trust_material[0])
    result = _verify(
        trust_material,
        document=document,
        signature=signature,
        minimum_generation=5,
        previously_revoked_key_ids=frozenset(),
    )
    assert result["revoked_key_ids"] == [trust_material[4]]


def test_trust_bundle_rejects_revocation_list_reordering(trust_material):
    document = dict(trust_material[2])
    document["revoked_key_ids"] = ["b" * 64, "a" * 64]
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_revocations_not_canonical"):
        sign_runtime_trust_bundle(document, root_signing_key=trust_material[0])


def test_trust_bundle_rejects_future_issue_time(trust_material):
    document = dict(trust_material[2])
    document["issued_at"] = "2027-01-01T00:00:00Z"
    signature = sign_runtime_trust_bundle(document, root_signing_key=trust_material[0])
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_issued_in_future"):
        _verify(trust_material, document=document, signature=signature)


def test_trust_bundle_rejects_active_key_outside_validity(trust_material):
    document = dict(trust_material[2])
    document["keys"] = [dict(document["keys"][0], not_after="2026-12-01T00:00:00Z")]
    signature = sign_runtime_trust_bundle(document, root_signing_key=trust_material[0])
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_active_key_outside_validity"):
        _verify(trust_material, document=document, signature=signature)


def test_trust_bundle_rejects_unknown_fields(trust_material):
    document = dict(trust_material[2], unexpected=True)
    with pytest.raises(RuntimeTrustBundleError, match="runtime_trust_bundle_document_invalid"):
        sign_runtime_trust_bundle(document, root_signing_key=trust_material[0])
