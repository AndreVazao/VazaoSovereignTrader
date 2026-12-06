"""Bridge signed runtime trust bundles to administrator-protected POSIX state.

This records verified generations/revocations only. It does not authorize or
launch connectors. The root public key must be provisioned independently by
an administrator/OS trust boundary; this module never initializes trust state.
"""
from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any, Mapping

from PC_ENGINE.core.canonical_json import canonicalize_json
from PC_ENGINE.core.connector_runtime_trust_bundle import (
    RuntimeTrustBundleError,
    verify_runtime_trust_bundle,
    runtime_trust_key_id,
)
from PC_ENGINE.core.protected_runtime_trust_state import (
    PosixProtectedTrustStateStore,
    ProtectedTrustStateError,
)


def verify_and_record_runtime_trust_bundle(
    document: Mapping[str, Any] | bytes | str,
    detached_signature: Mapping[str, str],
    *,
    trusted_root_public_key: bytes,
    expected_root_key_id: str,
    state_store: PosixProtectedTrustStateStore,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Verify a bundle against persisted state, then atomically record advancement.

    Same-generation input is idempotent only when the exact canonical bundle digest,
    generation and revocation set are already persisted. Higher generations may
    only add revocations. Missing/corrupt
    state, unsupported stores and concurrent conflicting updates fail closed.
    """
    if type(state_store) is not PosixProtectedTrustStateStore:
        raise RuntimeTrustBundleError("runtime_trust_bundle_state_store_unsupported")

    try:
        current = state_store.load()
    except ProtectedTrustStateError:
        raise RuntimeTrustBundleError("runtime_trust_bundle_protected_state_unavailable") from None

    try:
        verified = verify_runtime_trust_bundle(
            document,
            detached_signature,
            trusted_root_public_key=trusted_root_public_key,
            expected_root_key_id=expected_root_key_id,
            minimum_generation=current["generation"],
            previously_revoked_key_ids=frozenset(current["revoked_key_ids"]),
            now=now,
        )
    except RuntimeTrustBundleError:
        raise

    candidate_generation = verified["generation"]
    candidate_revocations = verified["revoked_key_ids"]
    current_revocations = current["revoked_key_ids"]
    candidate_digest = hashlib.sha256(canonicalize_json(verified)).hexdigest()

    if candidate_generation == current["generation"]:
        if (
            candidate_revocations != current_revocations
            or current.get("bundle_sha256") != candidate_digest
        ):
            raise RuntimeTrustBundleError("runtime_trust_bundle_same_generation_conflict")
        return verified

    try:
        state_store.advance(
            generation=candidate_generation,
            revoked_key_ids=candidate_revocations,
            bundle_sha256=candidate_digest,
        )
    except ProtectedTrustStateError:
        # Another process may have committed the exact same verified update.
        # Accept only that exact state; never treat a different concurrent write
        # as success and never reinitialize a missing/corrupt store.
        try:
            observed = state_store.load()
        except ProtectedTrustStateError:
            raise RuntimeTrustBundleError("runtime_trust_bundle_protected_state_unavailable") from None
        if (
            observed["generation"] == candidate_generation
            and observed["revoked_key_ids"] == candidate_revocations
            and observed.get("bundle_sha256") == candidate_digest
        ):
            return verified
        raise RuntimeTrustBundleError("runtime_trust_bundle_protected_state_conflict") from None

    return verified



def verify_and_record_runtime_trust_bundle_from_protected_root(
    document: Mapping[str, Any] | bytes | str,
    detached_signature: Mapping[str, str],
    *,
    state_store: PosixProtectedTrustStateStore,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Verify using the administrator-provisioned root key in protected storage.

    The root key is read from the fixed runtime-root.ed25519 file. This helper
    never creates, rotates or repairs that key. Missing or unsafe key material
    fails closed before bundle verification or trust-state advancement.
    """
    if type(state_store) is not PosixProtectedTrustStateStore:
        raise RuntimeTrustBundleError("runtime_trust_bundle_state_store_unsupported")
    try:
        root_public_key = state_store.load_root_public_key()
    except ProtectedTrustStateError:
        raise RuntimeTrustBundleError(
            "runtime_trust_bundle_protected_root_key_unavailable"
        ) from None
    return verify_and_record_runtime_trust_bundle(
        document,
        detached_signature,
        trusted_root_public_key=root_public_key,
        expected_root_key_id=runtime_trust_key_id(root_public_key),
        state_store=state_store,
        now=now,
    )
