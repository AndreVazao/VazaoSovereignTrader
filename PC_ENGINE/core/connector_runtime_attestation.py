from __future__ import annotations

"""Signed, content-addressed inventory for immutable Linux connector runtimes.

The signing key belongs to the offline release/packaging authority. Runtime
hosts receive only a separately pinned public-key trust store. This module does
not generate, persist, rotate, or revoke production keys.
"""

import base64
import hashlib
import json
import os
import stat

from pathlib import Path, PurePosixPath
from typing import Any, Mapping

from PC_ENGINE.core.canonical_json import canonicalize_json
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


class RuntimeAttestationError(ValueError):
    """Raised when a runtime inventory or its signature is not trustworthy."""


_SCHEMA = "vst.runtime-inventory.v1"
_DOMAIN = b"VST-CONNECTOR-RUNTIME-INVENTORY\x00v1\x00"
_MAX_ENTRIES = 100_000
_MAX_TOTAL_FILE_BYTES = 2 * 1024 * 1024 * 1024
_MAX_ENVELOPE_BYTES = 16 * 1024 * 1024


def _canonical_json(value: Any) -> bytes:
    try:
        return canonicalize_json(value)
    except (TypeError, ValueError):
        raise RuntimeAttestationError("runtime_inventory_not_canonicalizable") from None


def _validate_inventory_document(inventory: Any) -> dict[str, Any]:
    """Reject malformed or ambiguous inventory documents before signing/verifying."""
    if not isinstance(inventory, Mapping) or set(inventory) != {
        "executable", "entries", "schema"
    }:
        raise RuntimeAttestationError("runtime_inventory_document_invalid")
    if inventory.get("schema") != _SCHEMA:
        raise RuntimeAttestationError("runtime_inventory_schema_invalid")
    executable = inventory.get("executable")
    entries = inventory.get("entries")
    if (
        not isinstance(executable, str)
        or not executable
        or "\x00" in executable
        or not isinstance(entries, list)
        or not entries
        or len(entries) > _MAX_ENTRIES
    ):
        raise RuntimeAttestationError("runtime_inventory_document_invalid")

    previous_path: str | None = None
    seen: set[str] = set()
    executable_entry: dict[str, Any] | None = None
    total_bytes = 0
    for entry in entries:
        if not isinstance(entry, dict):
            raise RuntimeAttestationError("runtime_inventory_entry_invalid")
        kind = entry.get("kind")
        expected_keys = (
            {"kind", "mode", "path"}
            if kind == "directory"
            else {"kind", "mode", "path", "sha256", "size"}
            if kind == "file"
            else set()
        )
        if not expected_keys or set(entry) != expected_keys:
            raise RuntimeAttestationError("runtime_inventory_entry_invalid")
        path = entry.get("path")
        mode = entry.get("mode")
        if (
            not isinstance(path, str)
            or not path
            or "\x00" in path
            or not isinstance(mode, int)
            or isinstance(mode, bool)
            or mode < 0
            or mode > 0o7777
        ):
            raise RuntimeAttestationError("runtime_inventory_entry_invalid")
        parsed_path = PurePosixPath(path)
        if (
            parsed_path.is_absolute()
            or parsed_path.as_posix() != path
            or any(part in {"", ".", ".."} for part in parsed_path.parts)
            or (path == "." and kind != "directory")
        ):
            raise RuntimeAttestationError("runtime_inventory_path_not_normalized")
        if path in seen or (previous_path is not None and path <= previous_path):
            raise RuntimeAttestationError("runtime_inventory_entries_not_canonical")
        seen.add(path)
        previous_path = path

        if kind == "file":
            size = entry.get("size")
            digest = entry.get("sha256")
            if (
                not isinstance(size, int)
                or isinstance(size, bool)
                or size < 0
                or not isinstance(digest, str)
                or len(digest) != 64
                or any(char not in "0123456789abcdef" for char in digest)
            ):
                raise RuntimeAttestationError("runtime_inventory_file_metadata_invalid")
            total_bytes += size
            if total_bytes > _MAX_TOTAL_FILE_BYTES:
                raise RuntimeAttestationError("runtime_inventory_byte_limit_exceeded")
        if path == executable:
            executable_entry = entry

    if (
        executable_entry is None
        or executable_entry["kind"] != "file"
        or not executable_entry["mode"] & 0o111
    ):
        raise RuntimeAttestationError("runtime_inventory_executable_invalid")
    return dict(inventory)


def _raw_public_key(key: Ed25519PublicKey) -> bytes:
    return key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )


def runtime_key_id(public_key: Ed25519PublicKey | bytes) -> str:
    """Return the full SHA-256 fingerprint of a raw Ed25519 public key."""
    if isinstance(public_key, bytes):
        raw = public_key
    elif isinstance(public_key, Ed25519PublicKey):
        raw = _raw_public_key(public_key)
    else:
        raise RuntimeAttestationError("runtime_public_key_invalid")
    if len(raw) != 32:
        raise RuntimeAttestationError("runtime_public_key_invalid")
    return hashlib.sha256(raw).hexdigest()


def _relative_path(root: Path, path: Path) -> str:
    try:
        value = path.relative_to(root).as_posix()
    except ValueError:
        raise RuntimeAttestationError("runtime_inventory_path_escape") from None
    if value in {"", "."}:
        return "."
    parsed = PurePosixPath(value)
    if parsed.is_absolute() or any(part in {"", ".", ".."} for part in parsed.parts):
        raise RuntimeAttestationError("runtime_inventory_path_not_normalized")
    return value


def _check_mode(metadata: os.stat_result, *, directory: bool, label: str) -> None:
    expected = stat.S_ISDIR(metadata.st_mode) if directory else stat.S_ISREG(metadata.st_mode)
    if not expected:
        raise RuntimeAttestationError(f"{label}_type_invalid")
    if metadata.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        raise RuntimeAttestationError(f"{label}_group_or_world_writable")
    if not directory and metadata.st_nlink != 1:
        raise RuntimeAttestationError(f"{label}_hard_linked")


def _hash_file(path: Path, before: os.stat_result) -> str:
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(path, flags)
    except OSError:
        raise RuntimeAttestationError("runtime_inventory_file_open_denied") from None
    digest = hashlib.sha256()
    try:
        opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or opened.st_dev != before.st_dev
            or opened.st_ino != before.st_ino
            or opened.st_nlink != 1
            or opened.st_size != before.st_size
            or before.st_size < 0
        ):
            raise RuntimeAttestationError("runtime_inventory_file_changed_during_scan")
        remaining = before.st_size
        while remaining:
            chunk = os.read(descriptor, min(1024 * 1024, remaining))
            if not chunk:
                raise RuntimeAttestationError("runtime_inventory_file_changed_during_scan")
            digest.update(chunk)
            remaining -= len(chunk)
        # Read at most one sentinel byte beyond the recorded size. This detects
        # concurrent growth without allowing an unbounded hash/read loop.
        if os.read(descriptor, 1):
            raise RuntimeAttestationError("runtime_inventory_file_changed_during_scan")
        after_fd = os.fstat(descriptor)
        after_path = path.lstat()
        stable_fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
        if any(getattr(opened, field) != getattr(after_fd, field) for field in stable_fields):
            raise RuntimeAttestationError("runtime_inventory_file_changed_during_scan")
        if any(getattr(after_fd, field) != getattr(after_path, field) for field in stable_fields):
            raise RuntimeAttestationError("runtime_inventory_file_replaced_during_scan")
    except OSError:
        raise RuntimeAttestationError("runtime_inventory_file_read_failed") from None
    finally:
        os.close(descriptor)
    return digest.hexdigest()


def build_runtime_inventory(
    runtime_root: str | os.PathLike[str],
    *,
    executable_relative_path: str,
) -> dict[str, Any]:
    """Hash every directory and regular file below a trusted package root.

    The caller must separately ensure that the package root and all ancestors
    are protected from modification by the worker identity. This scan detects
    content, type, link-count and permission drift; it is not a filesystem
    snapshot and does not by itself close privileged-writer TOCTOU races.
    """
    raw_root = Path(runtime_root)
    if not raw_root.is_absolute():
        raise RuntimeAttestationError("runtime_inventory_root_must_be_absolute")
    try:
        root = raw_root.resolve(strict=True)
        root_metadata = raw_root.lstat()
    except (OSError, RuntimeError):
        raise RuntimeAttestationError("runtime_inventory_root_unavailable") from None
    if root != raw_root or stat.S_ISLNK(root_metadata.st_mode):
        raise RuntimeAttestationError("runtime_inventory_root_symlink")
    _check_mode(root_metadata, directory=True, label="runtime_inventory_root")

    if (
        not isinstance(executable_relative_path, str)
        or not executable_relative_path
        or "\x00" in executable_relative_path
    ):
        raise RuntimeAttestationError("runtime_inventory_executable_path_invalid")
    executable_rel = PurePosixPath(executable_relative_path)
    if (
        executable_rel.is_absolute()
        or executable_rel.as_posix() != executable_relative_path
        or any(part in {"", ".", ".."} for part in executable_rel.parts)
    ):
        raise RuntimeAttestationError("runtime_inventory_executable_path_invalid")

    entries: list[dict[str, Any]] = []
    pending = [root]
    directory_snapshots: dict[str, tuple[int, int, int, int]] = {}
    discovered_entries = 1  # Include the runtime root itself.
    total_file_bytes = 0

    while pending:
        directory = pending.pop()
        try:
            before_dir = directory.lstat()
            _check_mode(before_dir, directory=True, label="runtime_inventory_directory")
            relative_dir = _relative_path(root, directory)
            directory_snapshots[relative_dir] = (
                before_dir.st_dev,
                before_dir.st_ino,
                before_dir.st_mtime_ns,
                before_dir.st_ctime_ns,
            )
            entries.append({
                "kind": "directory",
                "mode": stat.S_IMODE(before_dir.st_mode),
                "path": relative_dir,
            })
            children = []
            with os.scandir(directory) as iterator:
                for child in iterator:
                    discovered_entries += 1
                    if discovered_entries > _MAX_ENTRIES:
                        raise RuntimeAttestationError(
                            "runtime_inventory_entry_limit_exceeded"
                        )
                    children.append(child)
            children.sort(key=lambda item: item.name)
        except RuntimeAttestationError:
            raise
        except OSError:
            raise RuntimeAttestationError("runtime_inventory_directory_read_failed") from None

        for child in children:
            path = Path(child.path)
            try:
                metadata = path.lstat()
            except OSError:
                raise RuntimeAttestationError("runtime_inventory_entry_unavailable") from None
            if stat.S_ISLNK(metadata.st_mode):
                raise RuntimeAttestationError("runtime_inventory_symlink_forbidden")
            relative = _relative_path(root, path)
            if stat.S_ISDIR(metadata.st_mode):
                _check_mode(metadata, directory=True, label="runtime_inventory_directory")
                pending.append(path)
                continue
            _check_mode(metadata, directory=False, label="runtime_inventory_file")
            if metadata.st_size < 0 or total_file_bytes + metadata.st_size > _MAX_TOTAL_FILE_BYTES:
                raise RuntimeAttestationError("runtime_inventory_byte_limit_exceeded")
            total_file_bytes += metadata.st_size
            digest = _hash_file(path, metadata)
            entries.append({
                "kind": "file",
                "mode": stat.S_IMODE(metadata.st_mode),
                "path": relative,
                "sha256": digest,
                "size": metadata.st_size,
            })
            if len(entries) > _MAX_ENTRIES:
                raise RuntimeAttestationError("runtime_inventory_entry_limit_exceeded")

    for relative, expected in directory_snapshots.items():
        directory = root if relative == "." else root.joinpath(*PurePosixPath(relative).parts)
        try:
            current = directory.lstat()
        except OSError:
            raise RuntimeAttestationError("runtime_inventory_directory_changed_during_scan") from None
        actual = (current.st_dev, current.st_ino, current.st_mtime_ns, current.st_ctime_ns)
        if actual != expected:
            raise RuntimeAttestationError("runtime_inventory_directory_changed_during_scan")

    entries.sort(key=lambda item: item["path"])
    executable_entry = next(
        (item for item in entries if item["path"] == executable_rel.as_posix()),
        None,
    )
    if executable_entry is None or executable_entry["kind"] != "file":
        raise RuntimeAttestationError("runtime_inventory_executable_missing")
    if not executable_entry["mode"] & 0o111:
        raise RuntimeAttestationError("runtime_inventory_executable_not_executable")

    return {
        "executable": executable_rel.as_posix(),
        "entries": entries,
        "schema": _SCHEMA,
    }


def create_runtime_attestation(
    inventory: Mapping[str, Any],
    *,
    signing_key: Ed25519PrivateKey,
) -> dict[str, Any]:
    """Sign an already-built inventory using an offline release private key."""
    if not isinstance(signing_key, Ed25519PrivateKey):
        raise RuntimeAttestationError("runtime_signing_key_invalid")
    validated_inventory = _validate_inventory_document(inventory)
    canonical = _canonical_json(validated_inventory)
    public_key = _raw_public_key(signing_key.public_key())
    signature = signing_key.sign(_DOMAIN + canonical)
    return {
        "inventory": validated_inventory,
        "key_id": runtime_key_id(public_key),
        "schema": _SCHEMA,
        "signature": base64.b64encode(signature).decode("ascii"),
    }


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeAttestationError("runtime_attestation_duplicate_json_key")
        result[key] = value
    return result


def verify_runtime_attestation(
    envelope: Mapping[str, Any] | bytes | str,
    runtime_root: str | os.PathLike[str],
    *,
    executable_relative_path: str,
    trusted_public_keys: Mapping[str, bytes],
    revoked_key_ids: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Verify a pinned signer, signature and exact on-disk runtime inventory."""
    if isinstance(envelope, bytes):
        raw = envelope
    elif isinstance(envelope, str):
        raw = envelope.encode("utf-8")
    elif isinstance(envelope, Mapping):
        raw = _canonical_json(dict(envelope))
    else:
        raise RuntimeAttestationError("runtime_attestation_format_invalid")
    if len(raw) > _MAX_ENVELOPE_BYTES:
        raise RuntimeAttestationError("runtime_attestation_too_large")
    try:
        parsed = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    except RuntimeAttestationError:
        raise
    except (UnicodeError, json.JSONDecodeError):
        raise RuntimeAttestationError("runtime_attestation_json_invalid") from None
    if not isinstance(parsed, dict) or set(parsed) != {"inventory", "key_id", "schema", "signature"}:
        raise RuntimeAttestationError("runtime_attestation_envelope_invalid")
    if parsed["schema"] != _SCHEMA or not isinstance(parsed["key_id"], str):
        raise RuntimeAttestationError("runtime_attestation_schema_invalid")
    key_id = parsed["key_id"]
    if key_id in revoked_key_ids:
        raise RuntimeAttestationError("runtime_attestation_signing_key_revoked")
    raw_public = trusted_public_keys.get(key_id)
    if not isinstance(raw_public, bytes) or len(raw_public) != 32:
        raise RuntimeAttestationError("runtime_attestation_signer_untrusted")
    if runtime_key_id(raw_public) != key_id:
        raise RuntimeAttestationError("runtime_attestation_trust_store_key_mismatch")
    validated_inventory = _validate_inventory_document(parsed["inventory"])
    try:
        signature = base64.b64decode(parsed["signature"], validate=True)
        public_key = Ed25519PublicKey.from_public_bytes(raw_public)
        public_key.verify(
            signature,
            _DOMAIN + _canonical_json(validated_inventory),
        )
    except (InvalidSignature, ValueError, TypeError):
        raise RuntimeAttestationError("runtime_attestation_signature_invalid") from None

    actual = build_runtime_inventory(
        runtime_root,
        executable_relative_path=executable_relative_path,
    )
    if _canonical_json(actual) != _canonical_json(parsed["inventory"]):
        raise RuntimeAttestationError("runtime_attestation_inventory_mismatch")
    return actual
