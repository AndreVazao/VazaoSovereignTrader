"""Consistent, verified backups for the durable SQLite learning memory.

This utility is intentionally explicit: it never overwrites an existing backup,
never deletes source data, and never enables cloud sync or execution authority.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import stat
import tempfile
import time
from pathlib import Path


_REQUIRED_TABLES = {"learning_records", "learning_events"}
_MANIFEST_SCHEMA_VERSION = 1

_MAX_MANIFEST_BYTES = 64 * 1024


def _manifest_object_without_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    payload: dict[str, object] = {}
    for key, value in pairs:
        if key in payload:
            raise ValueError("backup_manifest_duplicate_key")
        payload[key] = value
    return payload


def _stable_snapshot(path: Path, *, max_bytes: int | None = None) -> tuple[Path, int, str]:
    """Copy one regular, single-link file from a stable descriptor into a private snapshot."""
    try:
        before_path = path.lstat()
    except FileNotFoundError:
        raise
    except OSError as exc:
        raise OSError("backup_file_unavailable") from exc
    if path.is_symlink() or not path.is_file() or before_path.st_nlink != 1:
        raise OSError("backup_file_not_regular_single_link")

    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    source_fd = os.open(path, flags)
    descriptor: int | None = None
    snapshot: Path | None = None
    try:
        opened = os.fstat(source_fd)
        if max_bytes is not None and opened.st_size > max_bytes:
            raise OSError("backup_file_exceeds_snapshot_limit")
        if (
            not stat.S_ISREG(opened.st_mode)
            or opened.st_nlink != 1
            or (opened.st_dev, opened.st_ino) != (before_path.st_dev, before_path.st_ino)
        ):
            raise OSError("backup_file_identity_changed")

        descriptor, temporary_name = tempfile.mkstemp(prefix=".vst-verified-snapshot-")
        snapshot = Path(temporary_name)
        digest = hashlib.sha256()
        copied = 0
        target_stream = os.fdopen(descriptor, "wb")
        descriptor = None  # Ownership transferred to target_stream.
        with target_stream as target:
            while True:
                chunk = os.read(source_fd, 1024 * 1024)
                if not chunk:
                    break
                if max_bytes is not None and copied + len(chunk) > max_bytes:
                    raise OSError("backup_file_exceeds_snapshot_limit")
                target.write(chunk)
                digest.update(chunk)
                copied += len(chunk)
            target.flush()
            os.fsync(target.fileno())
        after = os.fstat(source_fd)
        stable_fields_before = (
            opened.st_dev, opened.st_ino, opened.st_size,
            getattr(opened, "st_mtime_ns", int(opened.st_mtime * 1_000_000_000)),
            getattr(opened, "st_ctime_ns", int(opened.st_ctime * 1_000_000_000)),
            opened.st_nlink,
        )
        stable_fields_after = (
            after.st_dev, after.st_ino, after.st_size,
            getattr(after, "st_mtime_ns", int(after.st_mtime * 1_000_000_000)),
            getattr(after, "st_ctime_ns", int(after.st_ctime * 1_000_000_000)),
            after.st_nlink,
        )
        if stable_fields_before != stable_fields_after or copied != after.st_size:
            raise OSError("backup_file_changed_during_snapshot")
        return snapshot, copied, digest.hexdigest()
    except Exception:
        if snapshot is not None:
            snapshot.unlink(missing_ok=True)
        raise
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(source_fd)


def _read_manifest_secure(path: Path) -> dict[str, object]:
    snapshot, size, _ = _stable_snapshot(path, max_bytes=_MAX_MANIFEST_BYTES)
    try:
        if size > _MAX_MANIFEST_BYTES:
            raise ValueError("backup_manifest_too_large")
        payload = json.loads(
            snapshot.read_text(encoding="utf-8"), object_pairs_hook=_manifest_object_without_duplicates
        )
    finally:
        snapshot.unlink(missing_ok=True)
    if not isinstance(payload, dict):
        raise ValueError("backup_manifest_invalid")
    if (
        set(payload) != {"schema_version", "backup_filename", "size_bytes", "sha256", "created_at_unix"}
        or type(payload.get("schema_version")) is not int
        or payload.get("schema_version") != _MANIFEST_SCHEMA_VERSION
        or payload.get("backup_filename") != path.name.removesuffix(".manifest.json")
        or type(payload.get("size_bytes")) is not int
        or payload["size_bytes"] < 0
        or type(payload.get("created_at_unix")) is not int
        or payload["created_at_unix"] < 0
        or not isinstance(payload.get("sha256"), str)
        or len(payload["sha256"]) != 64
        or any(ch not in "0123456789abcdef" for ch in payload["sha256"])
    ):
        raise ValueError("backup_manifest_invalid")
    return payload



def _manifest_path(backup: Path) -> Path:
    return backup.with_name(backup.name + ".manifest.json")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _publish_manifest(backup: Path) -> None:
    manifest = {
        "schema_version": _MANIFEST_SCHEMA_VERSION,
        "backup_filename": backup.name,
        "size_bytes": backup.stat().st_size,
        "sha256": _sha256_file(backup),
        "created_at_unix": int(time.time()),
    }
    destination = _manifest_path(backup)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(manifest, stream, ensure_ascii=False, sort_keys=True, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, destination)
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


def backup_learning_memory(
    source_path: str | Path,
    destination_path: str | Path,
) -> Path:
    """Create a consistent SQLite backup and verify it before publishing it.

    SQLite's backup API captures a consistent snapshot even when the source uses
    WAL mode or has another connection open. The completed temporary database is
    integrity-checked and schema-checked before it becomes the destination.
    Existing destinations are rejected so a scheduled backup cannot silently
    destroy an earlier recovery point.
    """
    source = Path(source_path).expanduser()
    destination = Path(destination_path).expanduser()

    if source.resolve() == destination.resolve():
        raise ValueError("backup_destination_must_differ_from_source")
    if not source.exists() or not source.is_file():
        raise FileNotFoundError("learning_memory_source_not_found")
    if destination.exists():
        raise FileExistsError("backup_destination_already_exists")

    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent
    )
    os.close(descriptor)
    temporary = Path(temporary_name)

    source_db: sqlite3.Connection | None = None
    backup_db: sqlite3.Connection | None = None
    try:
        source_db = sqlite3.connect(str(source), timeout=10.0)
        backup_db = sqlite3.connect(str(temporary), timeout=10.0)
        source_db.backup(backup_db)

        integrity = backup_db.execute("PRAGMA integrity_check").fetchone()
        if integrity is None or integrity[0] != "ok":
            raise sqlite3.DatabaseError("learning_memory_backup_integrity_check_failed")

        tables = {
            row[0]
            for row in backup_db.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        if not _REQUIRED_TABLES.issubset(tables):
            raise sqlite3.DatabaseError("learning_memory_backup_schema_incomplete")

        backup_db.close()
        backup_db = None
        source_db.close()
        source_db = None

        # Hard-link publication is atomic and fails rather than replacing a
        # destination created concurrently by another backup process.
        os.link(temporary, destination)
        temporary.unlink()
        try:
            _publish_manifest(destination)
        except Exception:
            destination.unlink(missing_ok=True)
            raise
        return destination
    finally:
        if backup_db is not None:
            backup_db.close()
        if source_db is not None:
            source_db.close()
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


def verify_learning_memory_backup(path: str | Path) -> dict[str, object]:
    """Verify a stable private snapshot; never inspect a path that can change mid-check."""
    backup = Path(path).expanduser()
    result: dict[str, object] = {
        "status": "missing", "path": str(backup), "integrity": None,
        "learning_records": None, "learning_events": None, "checksum": None,
        "manifest_status": "missing", "reason": "backup_not_found",
    }
    try:
        snapshot, actual_size, actual_hash = _stable_snapshot(backup)
    except FileNotFoundError:
        return result
    except OSError as exc:
        result.update(status="degraded", reason=f"backup_unreadable:{type(exc).__name__}")
        return result

    result.update(status="degraded", reason="backup_not_verified", checksum=actual_hash)
    manifest_path = _manifest_path(backup)
    try:
        try:
            manifest = _read_manifest_secure(manifest_path)
        except FileNotFoundError:
            result["manifest_status"] = "legacy_unverified"
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
            result.update(manifest_status="invalid", reason="backup_manifest_invalid")
            return result
        else:
            if manifest["size_bytes"] != actual_size or manifest["sha256"] != actual_hash:
                result.update(manifest_status="mismatch", reason="backup_checksum_mismatch")
                return result
            result["manifest_status"] = "verified"

        connection: sqlite3.Connection | None = None
        try:
            connection = sqlite3.connect(
                f"{snapshot.resolve().as_uri()}?mode=ro", uri=True, timeout=5.0
            )
            integrity_row = connection.execute("PRAGMA integrity_check").fetchone()
            integrity = integrity_row[0] if integrity_row else "no_integrity_result"
            result["integrity"] = integrity
            if integrity != "ok":
                result["reason"] = "backup_integrity_check_failed"
                return result
            tables = {
                row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall()
            }
            if not _REQUIRED_TABLES.issubset(tables):
                result["reason"] = "backup_schema_incomplete"
                return result
            result["learning_records"] = int(
                connection.execute("SELECT COUNT(*) FROM learning_records").fetchone()[0]
            )
            result["learning_events"] = int(
                connection.execute("SELECT COUNT(*) FROM learning_events").fetchone()[0]
            )
            result.update(status="healthy", reason=None)
            return result
        except (OSError, sqlite3.DatabaseError, ValueError) as exc:
            result["reason"] = f"backup_unreadable:{type(exc).__name__}"
            return result
        finally:
            if connection is not None:
                connection.close()
    finally:
        snapshot.unlink(missing_ok=True)


def restore_learning_memory_backup(
    backup_path: str | Path,
    destination_path: str | Path,
) -> Path:
    """Restore a verified, stable backup snapshot to a new path only."""
    backup = Path(backup_path).expanduser()
    destination = Path(destination_path).expanduser()
    if backup.resolve() == destination.resolve():
        raise ValueError("restore_destination_must_differ_from_backup")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("restore_destination_already_exists")

    verification = verify_learning_memory_backup(backup)
    if verification["status"] != "healthy":
        reason = verification.get("reason") or "backup_not_verified"
        raise sqlite3.DatabaseError(f"learning_memory_restore_source_not_healthy:{reason}")

    # Take a second stable snapshot and verify its exact bytes before SQLite opens it.
    snapshot, actual_size, actual_hash = _stable_snapshot(backup)
    try:
        manifest_path = _manifest_path(backup)
        if actual_hash != verification["checksum"]:
            raise sqlite3.DatabaseError("learning_memory_restore_source_changed")
        if verification["manifest_status"] == "verified":
            manifest = _read_manifest_secure(manifest_path)
            if manifest["size_bytes"] != actual_size or manifest["sha256"] != actual_hash:
                raise sqlite3.DatabaseError("learning_memory_restore_source_changed")
        elif verification["manifest_status"] != "legacy_unverified":
            raise sqlite3.DatabaseError("learning_memory_restore_manifest_not_trusted")
        return backup_learning_memory(snapshot, destination)
    finally:
        snapshot.unlink(missing_ok=True)


def _operator_cli(argv: list[str] | None = None) -> int:
    """Explicit operator interface; it never selects or replaces the live vault."""
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        description="Create, verify, or restore a VST learning-memory backup."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    backup_parser = commands.add_parser("backup", help="Create a new backup and manifest.")
    backup_parser.add_argument("--source", required=True, help="SQLite learning database.")
    backup_parser.add_argument("--destination", required=True, help="New backup file path.")
    verify_parser = commands.add_parser("verify", help="Read-only backup verification.")
    verify_parser.add_argument("--backup", required=True, help="Backup SQLite file.")
    restore_parser = commands.add_parser("restore", help="Restore to a new, separate path.")
    restore_parser.add_argument("--backup", required=True, help="Verified backup SQLite file.")
    restore_parser.add_argument("--destination", required=True, help="New recovery database path.")
    args = parser.parse_args(argv)

    try:
        if args.command == "backup":
            created = backup_learning_memory(args.source, args.destination)
            result = verify_learning_memory_backup(created)
            print(json.dumps({"operation": "backup", "created": str(created), "verification": result},
                             ensure_ascii=False, sort_keys=True))
            return 0 if result["status"] == "healthy" else 2
        if args.command == "verify":
            result = verify_learning_memory_backup(args.backup)
            print(json.dumps(result, ensure_ascii=False, sort_keys=True))
            return 0 if result["status"] == "healthy" else 2
        restored = restore_learning_memory_backup(args.backup, args.destination)
        result = verify_learning_memory_backup(restored)
        print(json.dumps({"operation": "restore", "created": str(restored), "verification": result},
                         ensure_ascii=False, sort_keys=True))
        return 0 if result["status"] == "healthy" else 2
    except (OSError, ValueError, sqlite3.DatabaseError) as exc:
        print(json.dumps({"operation": args.command, "error": str(exc)}, ensure_ascii=False,
                         sort_keys=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(_operator_cli())
