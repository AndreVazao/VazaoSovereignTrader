"""Stable user-data vault outside the install directory.

The vault is deliberately separate from versioned application files so an
installer upgrade or uninstall can preserve learning state. This module only
resolves paths and writes a non-secret manifest; it never migrates, deletes,
restores, or uploads learning data automatically.
"""
from __future__ import annotations

import json
import os
import platform
import stat
import time
from pathlib import Path
from typing import Any


VAULT_DIRNAME = "VazaoSovereignTraderData"
MANIFEST_FILENAME = "vault_manifest.json"
VAULT_SCHEMA_VERSION = 1
_REQUIRED_CONTENTS = {"learning", "backups", "imports", "exports", "logs"}


class VaultManifestError(RuntimeError):
    """Raised when an existing vault manifest cannot be trusted or updated."""

    def __init__(self, reason: str, manifest_path: str | Path):
        self.reason = reason
        self.manifest_path = Path(manifest_path)
        super().__init__(f"{reason}: {self.manifest_path}")


def default_vault_path(
    *,
    environ: dict[str, str] | None = None,
    system: str | None = None,
    home: str | Path | None = None,
) -> Path:
    """Return a stable per-user vault path, never inside the install directory."""
    env = os.environ if environ is None else environ
    os_name = (system or platform.system()).lower()
    if os_name == "windows":
        base = env.get("LOCALAPPDATA") or env.get("APPDATA")
        if base:
            return Path(base).expanduser() / VAULT_DIRNAME / "vault"
    if os_name == "darwin":
        return Path(home or Path.home()).expanduser() / "Library" / "Application Support" / VAULT_DIRNAME / "vault"
    xdg = env.get("XDG_DATA_HOME")
    if xdg:
        return Path(xdg).expanduser() / VAULT_DIRNAME.lower() / "vault"
    return Path(home or Path.home()).expanduser() / ".local" / "share" / VAULT_DIRNAME.lower() / "vault"


def legacy_vault_path(*, environ: dict[str, str] | None = None, system: str | None = None, home: str | Path | None = None) -> Path:
    """Return the pre-separation vault location for non-destructive discovery."""
    env = os.environ if environ is None else environ
    os_name = (system or platform.system()).lower()
    if os_name == "windows":
        base = env.get("LOCALAPPDATA") or env.get("APPDATA")
        if base:
            return Path(base).expanduser() / "VazaoSovereignTrader" / "vault"
    if os_name == "darwin":
        return Path(home or Path.home()).expanduser() / "Library" / "Application Support" / "VazaoSovereignTrader" / "vault"
    xdg = env.get("XDG_DATA_HOME")
    if xdg:
        return Path(xdg).expanduser() / "vazaosovereigntrader" / "vault"
    return Path(home or Path.home()).expanduser() / ".local" / "share" / "vazaosovereigntrader" / "vault"


def vault_layout(root: str | Path) -> dict[str, Path]:
    """Canonical data layout shared by app versions."""
    base = Path(root).expanduser().resolve()
    return {
        "root": base,
        "learning": base / "learning",
        "backups": base / "backups",
        "imports": base / "imports",
        "exports": base / "exports",
        "logs": base / "logs",
        "manifest": base / MANIFEST_FILENAME,
    }


def _validate_manifest_payload(payload: Any, manifest_path: Path) -> dict[str, Any]:
    contents = payload.get("contents") if isinstance(payload, dict) else None
    valid = (
        isinstance(payload, dict)
        and type(payload.get("schema_version")) is int
        and payload.get("schema_version") == VAULT_SCHEMA_VERSION
        and payload.get("product") == "VazaoSovereignTrader"
        and type(payload.get("created_at_unix")) is int
        and type(payload.get("updated_at_unix")) is int
        and payload.get("preservation_policy") == "preserve_on_upgrade_and_uninstall"
        and isinstance(contents, dict)
        and _REQUIRED_CONTENTS.issubset(contents)
        and all(isinstance(contents[key], str) for key in _REQUIRED_CONTENTS)
    )
    if not valid:
        raise VaultManifestError("vault_manifest_schema_invalid", manifest_path)
    return payload


def _read_manifest_fd(manifest_path: Path, descriptor: int) -> dict[str, Any]:
    """Read only the opened regular single-link file; never follow a path again."""
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise VaultManifestError("vault_manifest_not_regular_file", manifest_path)
        if before.st_nlink != 1:
            raise VaultManifestError("vault_manifest_hardlinked", manifest_path)
        if before.st_size > 1024 * 1024:
            raise VaultManifestError("vault_manifest_too_large", manifest_path)
        chunks: list[bytes] = []
        remaining = before.st_size
        while remaining:
            chunk = os.read(descriptor, min(64 * 1024, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        # Read at most one byte beyond the original size. This detects growth
        # without allowing a concurrent writer to make memory use unbounded.
        sentinel = os.read(descriptor, 1)
        after = os.fstat(descriptor)
        if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
            raise VaultManifestError("vault_manifest_identity_changed", manifest_path)
        if after.st_nlink != 1:
            raise VaultManifestError("vault_manifest_hardlinked", manifest_path)
        if (
            remaining != 0
            or bool(sentinel)
            or before.st_size != after.st_size
            or sum(map(len, chunks)) != after.st_size
            or getattr(before, "st_mtime_ns", int(before.st_mtime * 1_000_000_000))
            != getattr(after, "st_mtime_ns", int(after.st_mtime * 1_000_000_000))
            or getattr(before, "st_ctime_ns", int(before.st_ctime * 1_000_000_000))
            != getattr(after, "st_ctime_ns", int(after.st_ctime * 1_000_000_000))
        ):
            raise VaultManifestError("vault_manifest_changed_during_read", manifest_path)
        try:
            payload = json.loads(b"".join(chunks).decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise VaultManifestError("vault_manifest_unreadable", manifest_path) from exc
        return _validate_manifest_payload(payload, manifest_path)
    finally:
        os.close(descriptor)


def _load_existing_manifest(manifest_path: Path) -> dict[str, Any] | None:
    """Load a manifest safely, rejecting symlinks, hardlinks and special files."""
    try:
        path_stat = manifest_path.lstat()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise VaultManifestError("vault_manifest_unreadable", manifest_path) from exc

    if stat.S_ISLNK(path_stat.st_mode):
        raise VaultManifestError("vault_manifest_symlink", manifest_path)
    if not stat.S_ISREG(path_stat.st_mode):
        raise VaultManifestError("vault_manifest_not_regular_file", manifest_path)
    if path_stat.st_nlink != 1:
        raise VaultManifestError("vault_manifest_hardlinked", manifest_path)

    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(manifest_path, flags)
    except OSError as exc:
        raise VaultManifestError("vault_manifest_unreadable", manifest_path) from exc

    opened = os.fstat(descriptor)
    if (
        not stat.S_ISREG(opened.st_mode)
        or opened.st_nlink != 1
        or (opened.st_dev, opened.st_ino) != (path_stat.st_dev, path_stat.st_ino)
    ):
        os.close(descriptor)
        raise VaultManifestError("vault_manifest_identity_changed", manifest_path)
    return _read_manifest_fd(manifest_path, descriptor)


def _default_manifest() -> dict[str, Any]:
    now = int(time.time())
    return {
        "schema_version": VAULT_SCHEMA_VERSION,
        "product": "VazaoSovereignTrader",
        "created_at_unix": now,
        "updated_at_unix": now,
        "preservation_policy": "preserve_on_upgrade_and_uninstall",
        "contents": {
            "learning": "persistent learning records; never execution authorization",
            "backups": "verified recovery snapshots",
            "imports": "quarantined candidate imports; not auto-applied",
            "exports": "explicit user-requested exports",
            "logs": "diagnostic logs; redact secrets before sharing",
        },
    }


def _create_manifest_once(manifest_path: Path, payload: dict[str, Any]) -> bool:
    """Create without replacement; return False if another initializer won."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(manifest_path, flags, 0o600)
    except FileExistsError:
        return False

    try:
        data = (json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        view = memoryview(data)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise OSError("manifest write made no progress")
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return True


def initialize_vault(root: str | Path | None = None) -> dict[str, Any]:
    """Create vault folders and create a manifest only when it does not exist.

    Existing manifests are immutable during initialization. Invalid evidence is
    preserved and initialization fails closed. O_EXCL prevents concurrent
    initializers from replacing one another's manifest.
    """
    paths = vault_layout(root if root is not None else default_vault_path())
    # Create only the root before validating existing evidence. A corrupt
    # manifest must not cause initialization to mutate the vault layout.
    paths["root"].mkdir(parents=True, exist_ok=True)
    manifest_path = paths["manifest"]
    try:
        existing = _load_existing_manifest(manifest_path)
    except VaultManifestError as exc:
        if exc.reason not in {"vault_manifest_unreadable", "vault_manifest_changed_during_read"}:
            raise
        existing = None
        last_error: VaultManifestError = exc
        for _ in range(50):
            time.sleep(0.01)
            try:
                existing = _load_existing_manifest(manifest_path)
                if existing is not None:
                    break
            except VaultManifestError as retry_error:
                last_error = retry_error
                if retry_error.reason not in {"vault_manifest_unreadable", "vault_manifest_changed_during_read"}:
                    raise
        if existing is None:
            raise last_error
    if existing is None:
        candidate = _default_manifest()
        if _create_manifest_once(manifest_path, candidate):
            existing = candidate
        else:
            # The competing creator may still be writing. Retry briefly, but
            # never repair or replace a file that remains unreadable.
            last_error: VaultManifestError | None = None
            for _ in range(50):
                try:
                    existing = _load_existing_manifest(manifest_path)
                    if existing is not None:
                        break
                except VaultManifestError as exc:
                    last_error = exc
                    if exc.reason not in {"vault_manifest_unreadable", "vault_manifest_changed_during_read"}:
                        raise
                    time.sleep(0.01)
            if existing is None:
                if last_error is not None:
                    raise last_error
                raise VaultManifestError("vault_manifest_creation_race", manifest_path)

    for key in ("learning", "backups", "imports", "exports", "logs"):
        paths[key].mkdir(parents=True, exist_ok=True)

    return {
        "root": str(paths["root"]),
        "paths": {key: str(value) for key, value in paths.items()},
        "manifest": existing,
    }


def validate_vault(root: str | Path) -> dict[str, Any]:
    """Read-only vault validation; it never creates or repairs anything."""
    paths = vault_layout(root)
    result: dict[str, Any] = {"status": "missing", "root": str(paths["root"]), "checks": {}}
    if not paths["root"].is_dir():
        result["reason"] = "vault_directory_missing"
        return result

    try:
        payload = _load_existing_manifest(paths["manifest"])
    except VaultManifestError as exc:
        result["status"] = "invalid"
        result["reason"] = exc.reason
        return result
    if payload is None:
        result["status"] = "degraded"
        result["reason"] = "vault_manifest_missing"
        return result

    result["checks"] = {
        key: paths[key].is_dir()
        for key in ("learning", "backups", "imports", "exports", "logs")
    }
    result["status"] = "healthy" if all(result["checks"].values()) else "degraded"
    result["reason"] = None if result["status"] == "healthy" else "vault_subdirectory_missing"
    result["manifest"] = payload
    return result
