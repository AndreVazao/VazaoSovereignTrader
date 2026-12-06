from __future__ import annotations

import base64
import os
from datetime import datetime, timezone

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from PC_ENGINE.core.connector_runtime_trust_bundle import (
    RuntimeTrustBundleError,
    runtime_trust_key_id,
    sign_runtime_trust_bundle,
)
from PC_ENGINE.core.protected_runtime_trust_bundle import (
    verify_and_record_runtime_trust_bundle,
)
from PC_ENGINE.core.protected_runtime_trust_state import (
    PosixProtectedTrustStateStore,
    ProtectedTrustStateError,
)


pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX protected-state backend")
NOW = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def material(tmp_path):
    root = Ed25519PrivateKey.generate()
    root_public = root.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    leaf_public = Ed25519PrivateKey.generate().public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    leaf_id = runtime_trust_key_id(leaf_public)
    document = {
        "generation": 4,
        "issued_at": "2026-12-05T10:00:00Z",
        "keys": [{
            "algorithm": "Ed25519",
            "key_id": leaf_id,
            "not_after": "2030-01-01T00:00:00Z",
            "not_before": "2025-01-01T00:00:00Z",
            "public_key": base64.b64encode(leaf_public).decode("ascii"),
            "status": "active",
        }],
        "revoked_key_ids": [],
        "schema": "vst.runtime-trust.v1",
    }
    directory = tmp_path / "admin-state"
    directory.mkdir(mode=0o700)
    os.chmod(directory, 0o700)
    store = PosixProtectedTrustStateStore(
        directory / "runtime-trust.json", expected_uid=os.getuid()
    )
    store.initialize(generation=3)
    return root, root_public, leaf_id, document, store


def _bundle(material, *, generation=4, revoked=(), status=None):
    root, _root_public, leaf_id, original, _store = material
    document = {
        **original,
        "generation": generation,
        "revoked_key_ids": sorted(revoked),
        "keys": [
            {**original["keys"][0], "status": status or ("retired" if leaf_id in revoked else "active")}
        ],
    }
    signature = sign_runtime_trust_bundle(document, root_signing_key=root)
    return document, signature


def _apply(material, document, signature):
    _root, root_public, _leaf_id, _original, store = material
    return verify_and_record_runtime_trust_bundle(
        document,
        signature,
        trusted_root_public_key=root_public,
        expected_root_key_id=runtime_trust_key_id(root_public),
        state_store=store,
        now=NOW,
    )


def test_bridge_records_higher_signed_generation_and_revocations(material):
    _root, _public, leaf_id, _doc, store = material
    document, signature = _bundle(material, generation=5, revoked=[leaf_id])
    result = _apply(material, document, signature)
    assert result["generation"] == 5
    assert store.load()["generation"] == 5
    assert store.load()["revoked_key_ids"] == [leaf_id]


def test_bridge_accepts_identical_same_generation_idempotently(material):
    document, signature = _bundle(material)
    assert _apply(material, document, signature)["generation"] == 4
    assert _apply(material, document, signature)["generation"] == 4
    state = material[4].load()
    assert state["generation"] == 4
    assert len(state["bundle_sha256"]) == 64


def test_bridge_rejects_same_generation_bundle_mutation(material):
    leaf_id = material[2]
    original, original_signature = _bundle(material)
    _apply(material, original, original_signature)
    changed, changed_signature = _bundle(material, revoked=[leaf_id])
    with pytest.raises(RuntimeTrustBundleError, match="same_generation_conflict"):
        _apply(material, changed, changed_signature)
    assert material[4].load()["revoked_key_ids"] == []
    
    # Even a key-record change that preserves generation and revocations is
    # a different trust policy and must not be accepted as an idempotent retry.
    changed_keys, _ = _bundle(material)
    changed_keys["keys"][0]["not_after"] = "2031-01-01T00:00:00Z"
    changed_keys_signature = sign_runtime_trust_bundle(
        changed_keys, root_signing_key=material[0]
    )
    with pytest.raises(RuntimeTrustBundleError, match="same_generation_conflict"):
        _apply(material, changed_keys, changed_keys_signature)


def test_bridge_rejects_generation_rollback(material):
    document, signature = _bundle(material, generation=2)
    with pytest.raises(RuntimeTrustBundleError, match="rollback_detected"):
        _apply(material, document, signature)
    assert material[4].load()["generation"] == 3


def test_bridge_never_reactivates_previously_revoked_key(material):
    leaf_id = material[2]
    material[4].advance(generation=4, revoked_key_ids=[leaf_id])
    document, signature = _bundle(material, generation=5, revoked=[leaf_id], status="retired")
    document["keys"][0]["status"] = "active"
    with pytest.raises(RuntimeTrustBundleError, match="revoked_key_active"):
        _apply(material, document, signature)
    assert material[4].load()["generation"] == 4


def test_bridge_fails_closed_when_state_is_uninitialized(material):
    root, root_public, _leaf_id, _doc, store = material
    store.path.unlink()
    document, signature = _bundle(material, generation=5)
    with pytest.raises(RuntimeTrustBundleError, match="protected_state_unavailable"):
        verify_and_record_runtime_trust_bundle(
            document, signature,
            trusted_root_public_key=root_public,
            expected_root_key_id=runtime_trust_key_id(root_public),
            state_store=store, now=NOW,
        )


def test_bridge_fails_closed_on_corrupt_persisted_state(material):
    document, signature = _bundle(material, generation=5)
    store = material[4]
    store.path.write_bytes(b"corrupt")
    os.chmod(store.path, 0o600)
    with pytest.raises(RuntimeTrustBundleError, match="protected_state_unavailable"):
        _apply(material, document, signature)


def test_bridge_accepts_concurrent_identical_commit(material, monkeypatch):
    document, signature = _bundle(material, generation=5)
    store = material[4]
    original_advance = store.advance

    def commit_then_report_race(**kwargs):
        original_advance(**kwargs)
        raise ProtectedTrustStateError("simulated concurrent identical commit")

    monkeypatch.setattr(store, "advance", commit_then_report_race)
    assert _apply(material, document, signature)["generation"] == 5
    assert store.load()["generation"] == 5


def test_bridge_rejects_conflicting_concurrent_commit(material, monkeypatch):
    document, signature = _bundle(material, generation=5)
    store = material[4]
    original_advance = store.advance

    def commit_newer_then_report_race(**_kwargs):
        original_advance(generation=6, revoked_key_ids=[])
        raise ProtectedTrustStateError("simulated concurrent newer commit")

    monkeypatch.setattr(store, "advance", commit_newer_then_report_race)
    with pytest.raises(RuntimeTrustBundleError, match="protected_state_conflict"):
        _apply(material, document, signature)
    assert store.load()["generation"] == 6


def test_bridge_rejects_non_protected_store(material):
    document, signature = _bundle(material, generation=5)
    root_public = material[1]
    with pytest.raises(RuntimeTrustBundleError, match="state_store_unsupported"):
        verify_and_record_runtime_trust_bundle(
            document, signature,
            trusted_root_public_key=root_public,
            expected_root_key_id=runtime_trust_key_id(root_public),
            state_store=object(),
            now=NOW,
        )
