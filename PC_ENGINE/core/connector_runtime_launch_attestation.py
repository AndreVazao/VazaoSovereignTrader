from __future__ import annotations

"""Signed binding between a connector runtime inventory and its exact mount manifest.

This module is a verification primitive only. It does not launch workers, grant
connector permissions, provision trust roots, or enforce OS egress policy.
"""

import base64
import json
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from PC_ENGINE.core.canonical_json import canonicalize_json
from PC_ENGINE.core.connector_runtime_attestation import (
    RuntimeAttestationError,
    _validate_inventory_document,
    build_runtime_inventory,
    runtime_key_id,
)
from PC_ENGINE.core.connector_runtime_manifest import (
    RuntimeManifest,
    RuntimeManifestError,
    revalidate_runtime_manifest,
)


class RuntimeLaunchAttestationError(ValueError):
    """Raised when a signed runtime/manifest launch binding is invalid."""


_SCHEMA = "vst.runtime-launch-attestation.v1"
_DOMAIN = b"VST-CONNECTOR-RUNTIME-LAUNCH\x00v1\x00"
_MAX_ENVELOPE_BYTES = 16 * 1024 * 1024


def _fail(reason: str) -> None:
    raise RuntimeLaunchAttestationError(reason)


def _canonical(value: Any) -> bytes:
    try:
        return canonicalize_json(value)
    except (TypeError, ValueError):
        _fail("runtime_launch_attestation_not_canonicalizable")


def _manifest_document(manifest: RuntimeManifest) -> dict[str, Any]:
    """Serialize only a freshly revalidated, canonical, read-only manifest."""
    if not isinstance(manifest, RuntimeManifest):
        _fail("runtime_launch_manifest_required")
    try:
        canonical = revalidate_runtime_manifest(manifest)
    except RuntimeManifestError:
        _fail("runtime_launch_manifest_invalid")
    mounts: list[dict[str, Any]] = []
    for mount in canonical.mounts:
        source = str(mount.source)
        destination = str(mount.destination)
        if (
            not mount.source.is_absolute()
            or not mount.destination.is_absolute()
            or "\x00" in source
            or "\x00" in destination
            or PurePosixPath(source).as_posix() != source
            or PurePosixPath(destination).as_posix() != destination
        ):
            _fail("runtime_launch_manifest_path_invalid")
        mounts.append({
            "destination": destination,
            "is_directory": mount.is_directory,
            "read_only": True,
            "source": source,
        })
    return {
        "executable": str(canonical.executable),
        "mounts": mounts,
        "schema": "vst.runtime-launch-manifest.v1",
    }


def _validate_manifest_document(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != {"executable", "mounts", "schema"}:
        _fail("runtime_launch_manifest_document_invalid")
    if value["schema"] != "vst.runtime-launch-manifest.v1":
        _fail("runtime_launch_manifest_schema_invalid")
    executable = value["executable"]
    mounts = value["mounts"]
    if (
        not isinstance(executable, str)
        or not executable.startswith("/")
        or "\x00" in executable
        or not isinstance(mounts, list)
        or not mounts
        or len(mounts) > 4096
    ):
        _fail("runtime_launch_manifest_document_invalid")
    seen_destinations: set[str] = set()
    seen_sources: set[str] = set()
    executable_mounts = 0
    for mount in mounts:
        if not isinstance(mount, dict) or set(mount) != {
            "destination", "is_directory", "read_only", "source"
        }:
            _fail("runtime_launch_manifest_mount_invalid")
        source, destination = mount["source"], mount["destination"]
        if (
            not isinstance(source, str)
            or not isinstance(destination, str)
            or not source.startswith("/")
            or not destination.startswith("/")
            or "\x00" in source
            or "\x00" in destination
            or PurePosixPath(source).as_posix() != source
            or PurePosixPath(destination).as_posix() != destination
            or ".." in PurePosixPath(source).parts
            or ".." in PurePosixPath(destination).parts
            or type(mount["is_directory"]) is not bool
            or mount["read_only"] is not True
        ):
            _fail("runtime_launch_manifest_mount_invalid")
        if source in seen_sources or destination in seen_destinations:
            _fail("runtime_launch_manifest_duplicate_mount")
        seen_sources.add(source)
        seen_destinations.add(destination)
        if source == executable and destination == executable and not mount["is_directory"]:
            executable_mounts += 1
    if executable_mounts != 1:
        _fail("runtime_launch_manifest_executable_mount_invalid")
    if _canonical(value) != canonicalize_json(value):
        _fail("runtime_launch_manifest_not_canonical")
    return value


def _validate_mounted_sources_are_in_inventory(
    inventory: Mapping[str, Any],
    manifest_doc: Mapping[str, Any],
    runtime_root: str | Path,
) -> None:
    """Require every mounted host source to be covered by the signed inventory."""
    try:
        root = Path(runtime_root).resolve(strict=True)
    except (OSError, RuntimeError, TypeError):
        _fail("runtime_launch_attestation_runtime_root_invalid")
    entries = {
        entry["path"]: entry
        for entry in inventory["entries"]
    }
    for mount in manifest_doc["mounts"]:
        source = Path(mount["source"])
        try:
            relative = source.relative_to(root)
        except ValueError:
            _fail("runtime_launch_manifest_source_outside_inventory")
        relative_name = relative.as_posix() if relative.parts else "."
        entry = entries.get(relative_name)
        expected_kind = "directory" if mount["is_directory"] else "file"
        if entry is None or entry.get("kind") != expected_kind:
            _fail("runtime_launch_manifest_source_not_in_inventory")


def _public_bytes(key: Ed25519PublicKey) -> bytes:
    return key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )


def create_runtime_launch_attestation(
    inventory: Mapping[str, Any],
    manifest: RuntimeManifest,
    *,
    runtime_root: str | Path,
    signing_key: Ed25519PrivateKey,
) -> dict[str, Any]:
    """Sign the exact runtime inventory and exact canonical mount composition."""
    if not isinstance(signing_key, Ed25519PrivateKey):
        _fail("runtime_launch_signing_key_invalid")
    try:
        validated_inventory = _validate_inventory_document(inventory)
    except RuntimeAttestationError:
        _fail("runtime_launch_inventory_invalid")
    manifest_doc = _validate_manifest_document(_manifest_document(manifest))
    _validate_mounted_sources_are_in_inventory(
        validated_inventory, manifest_doc, runtime_root
    )
    payload = {
        "inventory": validated_inventory,
        "manifest": manifest_doc,
        "schema": _SCHEMA,
    }
    public_key = _public_bytes(signing_key.public_key())
    signature = signing_key.sign(_DOMAIN + _canonical(payload))
    return {
        **payload,
        "key_id": runtime_key_id(public_key),
        "signature": base64.b64encode(signature).decode("ascii"),
    }


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            _fail("runtime_launch_attestation_duplicate_json_key")
        result[key] = value
    return result


def verify_runtime_launch_attestation(
    envelope: Mapping[str, Any] | bytes | str,
    runtime_root: str,
    manifest: RuntimeManifest,
    *,
    executable_relative_path: str,
    trusted_public_keys: Mapping[str, bytes],
    revoked_key_ids: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Verify signer, signed manifest, expected manifest and on-disk inventory."""
    if isinstance(envelope, bytes):
        raw = envelope
    elif isinstance(envelope, str):
        raw = envelope.encode("utf-8")
    elif isinstance(envelope, Mapping):
        raw = _canonical(dict(envelope))
    else:
        _fail("runtime_launch_attestation_format_invalid")
    if len(raw) > _MAX_ENVELOPE_BYTES:
        _fail("runtime_launch_attestation_too_large")
    try:
        parsed = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    except RuntimeLaunchAttestationError:
        raise
    except (UnicodeError, json.JSONDecodeError):
        _fail("runtime_launch_attestation_json_invalid")
    expected_fields = {"inventory", "key_id", "manifest", "schema", "signature"}
    if not isinstance(parsed, dict) or set(parsed) != expected_fields:
        _fail("runtime_launch_attestation_envelope_invalid")
    if parsed["schema"] != _SCHEMA or not isinstance(parsed["key_id"], str):
        _fail("runtime_launch_attestation_schema_invalid")
    key_id = parsed["key_id"]
    if key_id in revoked_key_ids:
        _fail("runtime_launch_attestation_signer_revoked")
    raw_public = trusted_public_keys.get(key_id)
    if not isinstance(raw_public, bytes) or len(raw_public) != 32:
        _fail("runtime_launch_attestation_signer_untrusted")
    if runtime_key_id(raw_public) != key_id:
        _fail("runtime_launch_attestation_trust_key_mismatch")
    try:
        inventory = _validate_inventory_document(parsed["inventory"])
        signed_manifest = _validate_manifest_document(parsed["manifest"])
        expected_manifest = _validate_manifest_document(_manifest_document(manifest))
    except RuntimeAttestationError:
        _fail("runtime_launch_attestation_inventory_invalid")
    if _canonical(signed_manifest) != _canonical(expected_manifest):
        _fail("runtime_launch_attestation_manifest_mismatch")
    _validate_mounted_sources_are_in_inventory(
        inventory, signed_manifest, runtime_root
    )
    payload = {
        "inventory": inventory,
        "manifest": signed_manifest,
        "schema": _SCHEMA,
    }
    try:
        signature = base64.b64decode(parsed["signature"], validate=True)
        if base64.b64encode(signature).decode("ascii") != parsed["signature"]:
            _fail("runtime_launch_attestation_signature_encoding_invalid")
        Ed25519PublicKey.from_public_bytes(raw_public).verify(
            signature, _DOMAIN + _canonical(payload)
        )
    except RuntimeLaunchAttestationError:
        raise
    except (InvalidSignature, ValueError, TypeError):
        _fail("runtime_launch_attestation_signature_invalid")

    executable = signed_manifest["executable"]
    try:
        resolved_root = Path(runtime_root).resolve(strict=True)
        expected_executable = resolved_root.joinpath(
            *PurePosixPath(executable_relative_path).parts
        )
    except (OSError, RuntimeError, TypeError):
        _fail("runtime_launch_attestation_runtime_root_invalid")
    if (
        not expected_executable.is_absolute()
        or expected_executable != Path(executable)
        or executable_relative_path != inventory["executable"]
    ):
        _fail("runtime_launch_attestation_executable_path_mismatch")
    actual = build_runtime_inventory(
        runtime_root,
        executable_relative_path=executable_relative_path,
    )
    if _canonical(actual) != _canonical(inventory):
        _fail("runtime_launch_attestation_inventory_mismatch")
    return actual
