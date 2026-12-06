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
    verify_and_record_runtime_trust_bundle_from_protected_root,
)
from PC_ENGINE.core.protected_runtime_trust_state import (
    PosixProtectedTrustStateStore,
    ProtectedTrustStateError,
)

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX protected-state backend")
NOW = datetime(2026, 12, 6, 6, 0, tzinfo=timezone.utc)


@pytest.fixture
def store(tmp_path):
    directory = tmp_path / "admin-state"
    directory.mkdir(mode=0o700)
    os.chmod(directory, 0o700)
    result = PosixProtectedTrustStateStore(
        directory / "runtime-trust.json", expected_uid=os.getuid()
    )
    result.initialize(generation=3)
    return result


def _provision_root(store, raw: bytes) -> None:
    path = store.directory / "runtime-root.ed25519"
    path.write_bytes(raw)
    os.chmod(path, 0o600)


def _signed_bundle():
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
        "issued_at": "2026-12-06T05:00:00Z",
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
    return root, root_public, document, sign_runtime_trust_bundle(
        document, root_signing_key=root
    )


def test_loads_exact_raw_ed25519_root_key(store):
    _root, public, _document, _signature = _signed_bundle()
    _provision_root(store, public)
    assert store.load_root_public_key() == public


def test_missing_root_key_fails_closed(store):
    with pytest.raises(ProtectedTrustStateError, match="missing"):
        store.load_root_public_key()


def test_root_key_requires_exact_private_permissions(store):
    _root, public, _document, _signature = _signed_bundle()
    _provision_root(store, public)
    os.chmod(store.directory / "runtime-root.ed25519", 0o644)
    with pytest.raises(ProtectedTrustStateError, match="file_metadata_invalid"):
        store.load_root_public_key()


def test_root_key_rejects_symlink(store):
    _root, public, _document, _signature = _signed_bundle()
    target = store.directory / "root-target"
    target.write_bytes(public)
    os.chmod(target, 0o600)
    (store.directory / "runtime-root.ed25519").symlink_to(target)
    with pytest.raises(ProtectedTrustStateError, match="open_failed"):
        store.load_root_public_key()


def test_root_key_rejects_hard_link(store):
    _root, public, _document, _signature = _signed_bundle()
    _provision_root(store, public)
    os.link(store.directory / "runtime-root.ed25519", store.directory / "root-copy")
    with pytest.raises(ProtectedTrustStateError, match="file_metadata_invalid"):
        store.load_root_public_key()


@pytest.mark.parametrize("size", [0, 31, 33, 4096])
def test_root_key_rejects_non_32_byte_files(store, size):
    _provision_root(store, b"x" * size)
    with pytest.raises(ProtectedTrustStateError):
        store.load_root_public_key()


def test_wrapper_verifies_and_records_using_protected_root(store):
    _root, public, document, signature = _signed_bundle()
    _provision_root(store, public)
    result = verify_and_record_runtime_trust_bundle_from_protected_root(
        document, signature, state_store=store, now=NOW
    )
    assert result["generation"] == 4
    assert store.load()["generation"] == 4
    assert len(store.load()["bundle_sha256"]) == 64


def test_wrapper_fails_closed_when_protected_root_is_missing(store):
    _root, _public, document, signature = _signed_bundle()
    with pytest.raises(
        RuntimeTrustBundleError, match="protected_root_key_unavailable"
    ):
        verify_and_record_runtime_trust_bundle_from_protected_root(
            document, signature, state_store=store, now=NOW
        )
    assert store.load()["generation"] == 3
