"""Read-only health classification for the durable learning-memory database."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

_REQUIRED_TABLES = {"learning_records", "learning_events"}


def _probe_live_learning_memory(path: str) -> dict[str, object]:
    """Inspect the live SQLite database read-only, including committed WAL frames.

    Do not copy the main database file: in WAL mode committed pages may exist
    only in the -wal sidecar. SQLite's read-only connection resolves the WAL
    view without asking SQLite to checkpoint or modifying the source database.
    """
    database = Path(path).expanduser()
    if not database.exists() or not database.is_file():
        return {
            "status": "missing",
            "reason": "learning_memory_database_not_found",
            "integrity": None,
            "learning_records": None,
            "learning_events": None,
        }

    connection: sqlite3.Connection | None = None
    try:
        uri = f"{database.resolve().as_uri()}?mode=ro"
        connection = sqlite3.connect(uri, uri=True, timeout=5.0)
        connection.execute("PRAGMA query_only = ON")
        integrity_row = connection.execute("PRAGMA integrity_check").fetchone()
        integrity = integrity_row[0] if integrity_row else "no_integrity_result"
        if integrity != "ok":
            return {
                "status": "degraded",
                "reason": "live_database_integrity_check_failed",
                "integrity": integrity,
                "learning_records": None,
                "learning_events": None,
            }

        tables = {
            str(row[0])
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        if not _REQUIRED_TABLES.issubset(tables):
            return {
                "status": "degraded",
                "reason": "live_database_schema_incomplete",
                "integrity": integrity,
                "learning_records": None,
                "learning_events": None,
            }

        records = int(
            connection.execute("SELECT COUNT(*) FROM learning_records").fetchone()[0]
        )
        events = int(
            connection.execute("SELECT COUNT(*) FROM learning_events").fetchone()[0]
        )
        return {
            "status": "healthy",
            "reason": None,
            "integrity": integrity,
            "learning_records": records,
            "learning_events": events,
        }
    except (OSError, sqlite3.DatabaseError, ValueError) as exc:
        return {
            "status": "degraded",
            "reason": f"live_database_unreadable:{type(exc).__name__}",
            "integrity": None,
            "learning_records": None,
            "learning_events": None,
        }
    finally:
        if connection is not None:
            connection.close()


def build_learning_memory_health(memory: Any) -> dict[str, object]:
    """Inspect durable-memory storage without writing to it or creating a DB.

    This is a storage diagnostic, not a claim that the learning loop is active
    or that learned evidence is correct. It never changes trading permissions.
    Backup verification remains a separate operation over immutable backup
    files; this probe reads the live database through SQLite's WAL-aware URI.
    """
    base: dict[str, object] = {
        "component": "durable_learning_memory",
        "paper_only": True,
        "orders_submitted": False,
        "execution_authorized": False,
    }
    if memory is None:
        return {
            **base,
            "status": "NOT_CONFIGURED",
            "reason": "learning_memory_not_configured",
            "learning_records": None,
            "learning_events": None,
        }

    path = getattr(memory, "database_path", None)
    if not isinstance(path, str) or not path.strip():
        return {
            **base,
            "status": "UNKNOWN",
            "reason": "learning_memory_path_unavailable",
            "learning_records": None,
            "learning_events": None,
        }
    if path == ":memory:":
        return {
            **base,
            "status": "UNKNOWN",
            "reason": "in_memory_store_has_no_independent_read_only_probe",
            "learning_records": None,
            "learning_events": None,
        }

    probe = _probe_live_learning_memory(path)
    mapping = {"healthy": "HEALTHY", "degraded": "DEGRADED", "missing": "MISSING"}
    return {
        **base,
        "status": mapping.get(str(probe.get("status")), "UNKNOWN"),
        "reason": probe.get("reason"),
        "integrity": probe.get("integrity"),
        "learning_records": probe.get("learning_records"),
        "learning_events": probe.get("learning_events"),
    }
