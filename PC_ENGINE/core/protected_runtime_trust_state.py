"""Administrator-owned monotonic state for connector runtime trust.

This is a Linux/POSIX persistence primitive, not a hardware anti-rollback
counter. Production use requires an administrator-owned directory (normally
/root-owned) that is not writable by the VST service account. The operator must
also ensure every ancestor from the filesystem root to that directory is
administrator-controlled. The implementation rejects symlink components,
non-directory components, non-administrator-owned ancestors, and writable
ancestors unless they are root-owned sticky directories (such as /tmp).
Windows is intentionally unsupported
until an equivalent ACL + anti-rollback backend is implemented and independently
tested.
"""
from __future__ import annotations

try:
    import fcntl
except ImportError:  # Windows: backend remains explicitly unavailable.
    fcntl = None  # type: ignore[assignment]
import json
import os
import re
import secrets
import stat
from pathlib import Path
from typing import Any, Iterable


class ProtectedTrustStateError(RuntimeError):
    """Raised when protected trust state is unavailable or invalid."""


_MAX_STATE_BYTES = 64 * 1024
_SCHEMA = "vst.protected-trust-state.v2"
_LEGACY_SCHEMA = "vst.protected-trust-state.v1"
_BUNDLE_DIGEST = re.compile(r"^[0-9a-f]{64}$")


def _fail(reason: str) -> None:
    raise ProtectedTrustStateError(reason)


def _validate_ids(values: Iterable[str]) -> list[str]:
    if isinstance(values, (str, bytes)):
        _fail("protected_trust_state_revocations_invalid")
    try:
        result = list(values)
    except (TypeError, ValueError):
        _fail("protected_trust_state_revocations_invalid")
    if any(not isinstance(value, str) or len(value) != 64
           or any(char not in "0123456789abcdef" for char in value)
           for value in result):
        _fail("protected_trust_state_revocation_id_invalid")
    if result != sorted(set(result)):
        _fail("protected_trust_state_revocations_not_canonical")
    return result


class PosixProtectedTrustStateStore:
    """Root/admin-owned state with atomic durable updates and exclusive locking.

    expected_uid defaults to root. It is injectable only to permit isolated
    tests under an unprivileged CI account; production callers must not weaken
    this default. The containing directory must be exactly mode 0700 and each
    state/lock file exactly mode 0600, with one hard link and no symlinks.
    """

    def __init__(self, path: str | os.PathLike[str], *, expected_uid: int = 0):
        if os.name != "posix" or fcntl is None:
            _fail("protected_trust_state_platform_unsupported")
        if type(expected_uid) is not int or expected_uid < 0:
            _fail("protected_trust_state_owner_invalid")
        self.path = Path(path)
        if not self.path.is_absolute() or ".." in self.path.parts:
            _fail("protected_trust_state_path_invalid")
        # A state file named "*.lock" can alias another store's lock file
        # (for example state="trust" and state="trust.lock"). flock locks
        # inodes, so atomic replacement can split the exclusion boundary.
        if self.path.name.endswith(".lock"):
            _fail("protected_trust_state_lock_name_reserved")
        self.directory = self.path.parent
        self.expected_uid = expected_uid
        self.lock_path = self.directory / (self.path.name + ".lock")

    def _check_directory(self) -> None:
        # Validate every lexical path component without resolving through
        # symlinks. A safe final directory is insufficient if an untrusted
        # account can replace one of its ancestors and redirect future opens.
        current = Path(self.directory.anchor)
        # Validate the filesystem root itself before walking descendants. The
        # root component is part of the trust boundary just like every parent.
        for component in (None, *self.directory.parts[1:]):
            if component is not None:
                current = current / component
            try:
                info = os.lstat(current)
            except OSError as exc:
                raise ProtectedTrustStateError(
                    "protected_trust_state_directory_unavailable"
                ) from exc
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                _fail("protected_trust_state_directory_ancestor_type_invalid")
            if info.st_uid not in {self.expected_uid, 0}:
                _fail("protected_trust_state_directory_ancestor_owner_invalid")
            mode = stat.S_IMODE(info.st_mode)
            if mode & 0o022:
                root_sticky = info.st_uid == 0 and bool(info.st_mode & stat.S_ISVTX)
                if not root_sticky:
                    _fail("protected_trust_state_directory_ancestor_permissions_invalid")

        try:
            info = os.lstat(self.directory)
        except OSError as exc:
            raise ProtectedTrustStateError("protected_trust_state_directory_unavailable") from exc
        if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
            _fail("protected_trust_state_directory_type_invalid")
        if info.st_uid != self.expected_uid or stat.S_IMODE(info.st_mode) != 0o700:
            _fail("protected_trust_state_directory_permissions_invalid")

    def _read_regular(self, path: Path, *, missing_ok: bool) -> bytes | None:
        flags = (os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
                 | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0))
        try:
            fd = os.open(path, flags)
        except FileNotFoundError:
            if missing_ok:
                return None
            _fail("protected_trust_state_missing")
        except OSError as exc:
            raise ProtectedTrustStateError("protected_trust_state_open_failed") from exc
        try:
            before = os.fstat(fd)
            if (not stat.S_ISREG(before.st_mode) or before.st_uid != self.expected_uid
                    or stat.S_IMODE(before.st_mode) != 0o600 or before.st_nlink != 1
                    or before.st_size < 1 or before.st_size > _MAX_STATE_BYTES):
                _fail("protected_trust_state_file_metadata_invalid")
            chunks: list[bytes] = []
            remaining = before.st_size
            while remaining:
                chunk = os.read(fd, min(remaining, 8192))
                if not chunk:
                    _fail("protected_trust_state_truncated")
                chunks.append(chunk)
                remaining -= len(chunk)
            if os.read(fd, 1):
                _fail("protected_trust_state_grew_during_read")
            after = os.fstat(fd)
            identity_before = (before.st_dev, before.st_ino, before.st_size,
                               before.st_mtime_ns, before.st_ctime_ns)
            identity_after = (after.st_dev, after.st_ino, after.st_size,
                              after.st_mtime_ns, after.st_ctime_ns)
            if identity_before != identity_after:
                _fail("protected_trust_state_changed_during_read")
            return b"".join(chunks)
        finally:
            os.close(fd)

    def load_root_public_key(self) -> bytes:
        """Load the fixed administrator-provisioned Ed25519 root key.

        The key is a raw 32-byte public key at runtime-root.ed25519 inside the
        protected state directory. It is never generated or replaced here.
        The same owner/mode/link/symlink and stable-read checks as trust state
        apply. Provisioning and rotation remain administrator responsibilities.
        """
        root_path = self.directory / "runtime-root.ed25519"
        lock_fd = self._locked()
        try:
            raw = self._read_regular(root_path, missing_ok=False)
            assert raw is not None
            if len(raw) != 32:
                _fail("protected_trust_state_root_key_size_invalid")
            return raw
        finally:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)

    @staticmethod
    def _decode(raw: bytes) -> dict[str, Any]:
        def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
            result: dict[str, Any] = {}
            for key, value in items:
                if key in result:
                    _fail("protected_trust_state_duplicate_key")
                result[key] = value
            return result
        try:
            value = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs)
        except ProtectedTrustStateError:
            raise
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise ProtectedTrustStateError("protected_trust_state_json_invalid") from exc
        if not isinstance(value, dict):
            _fail("protected_trust_state_schema_invalid")
        schema = value.get("schema")
        if schema == _LEGACY_SCHEMA:
            if set(value) != {"generation", "revoked_key_ids", "schema"}:
                _fail("protected_trust_state_schema_invalid")
            bundle_sha256 = None
        elif schema == _SCHEMA:
            if set(value) != {"bundle_sha256", "generation", "revoked_key_ids", "schema"}:
                _fail("protected_trust_state_schema_invalid")
            bundle_sha256 = value.get("bundle_sha256")
            if bundle_sha256 is not None and (
                not isinstance(bundle_sha256, str) or not _BUNDLE_DIGEST.fullmatch(bundle_sha256)
            ):
                _fail("protected_trust_state_bundle_digest_invalid")
        else:
            _fail("protected_trust_state_schema_invalid")
        generation = value.get("generation")
        if type(generation) is not int or generation < 1:
            _fail("protected_trust_state_generation_invalid")
        revoked = _validate_ids(value.get("revoked_key_ids", []))
        canonical_value = {
            "generation": generation,
            "revoked_key_ids": revoked,
            "schema": schema,
        }
        if schema == _SCHEMA:
            canonical_value["bundle_sha256"] = bundle_sha256
        canonical = json.dumps(
            canonical_value,
            sort_keys=True, separators=(",", ":"), ensure_ascii=True,
        ).encode("ascii")
        if raw != canonical:
            _fail("protected_trust_state_not_canonical")
        return {
            "generation": generation,
            "revoked_key_ids": revoked,
            "bundle_sha256": bundle_sha256,
            "schema": _SCHEMA,
        }

    @staticmethod
    def _encode(
        generation: int, revoked: list[str], bundle_sha256: str | None = None
    ) -> bytes:
        if bundle_sha256 is not None and (
            not isinstance(bundle_sha256, str) or not _BUNDLE_DIGEST.fullmatch(bundle_sha256)
        ):
            _fail("protected_trust_state_bundle_digest_invalid")
        return json.dumps(
            {
                "bundle_sha256": bundle_sha256,
                "generation": generation,
                "revoked_key_ids": revoked,
                "schema": _SCHEMA,
            },
            sort_keys=True, separators=(",", ":"), ensure_ascii=True,
        ).encode("ascii")

    def _atomic_replace(self, data: bytes) -> None:
        if len(data) > _MAX_STATE_BYTES:
            _fail("protected_trust_state_size_limit_exceeded")
        temp = self.directory / (".trust-state-" + secrets.token_hex(16) + ".tmp")
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        fd: int | None = None
        try:
            fd = os.open(temp, flags, 0o600)
            os.fchmod(fd, 0o600)
            view = memoryview(data)
            while view:
                written = os.write(fd, view)
                if written <= 0:
                    _fail("protected_trust_state_write_failed")
                view = view[written:]
            os.fsync(fd)
            closing_fd = fd
            fd = None
            os.close(closing_fd)
            os.replace(temp, self.path)
            dir_fd = os.open(self.directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError as exc:
            raise ProtectedTrustStateError(
                "protected_trust_state_atomic_write_failed"
            ) from exc
        finally:
            if fd is not None:
                os.close(fd)
            try:
                temp.unlink()
            except FileNotFoundError:
                pass

    def _locked(self):
        self._check_directory()
        flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
        try:
            fd = os.open(self.lock_path, flags, 0o600)
        except OSError as exc:
            raise ProtectedTrustStateError("protected_trust_state_lock_open_failed") from exc
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != self.expected_uid
                or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
            os.close(fd)
            _fail("protected_trust_state_lock_metadata_invalid")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
        except OSError as exc:
            os.close(fd)
            raise ProtectedTrustStateError("protected_trust_state_lock_failed") from exc
        return fd

    def load(self) -> dict[str, Any]:
        lock_fd = self._locked()
        try:
            raw = self._read_regular(self.path, missing_ok=False)
            assert raw is not None
            return self._decode(raw)
        finally:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)

    def initialize(self, *, generation: int = 1,
                   revoked_key_ids: Iterable[str] = ()) -> dict[str, Any]:
        if type(generation) is not int or generation < 1:
            _fail("protected_trust_state_generation_invalid")
        revoked = _validate_ids(revoked_key_ids)
        lock_fd = self._locked()
        try:
            existing = self._read_regular(self.path, missing_ok=True)
            if existing is not None:
                _fail("protected_trust_state_already_initialized")
            self._atomic_replace(self._encode(generation, revoked))
            return {
                "generation": generation, "revoked_key_ids": revoked,
                "bundle_sha256": None, "schema": _SCHEMA,
            }
        finally:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)

    def advance(self, *, generation: int,
                revoked_key_ids: Iterable[str],
                bundle_sha256: str | None = None) -> dict[str, Any]:
        if type(generation) is not int or generation < 1:
            _fail("protected_trust_state_generation_invalid")
        revoked = _validate_ids(revoked_key_ids)
        lock_fd = self._locked()
        try:
            raw = self._read_regular(self.path, missing_ok=False)
            assert raw is not None
            current = self._decode(raw)
            if generation <= current["generation"]:
                _fail("protected_trust_state_generation_not_increasing")
            if not set(current["revoked_key_ids"]).issubset(revoked):
                _fail("protected_trust_state_revocation_rollback")
            self._atomic_replace(self._encode(generation, revoked, bundle_sha256))
            return {
                "generation": generation,
                "revoked_key_ids": revoked,
                "bundle_sha256": bundle_sha256,
                "schema": _SCHEMA,
            }
        finally:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)
