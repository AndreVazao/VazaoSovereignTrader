# Durable Learning Memory (SQLite)

**Status:** SQLite adapter is wired into `SovereignEngine` and the autonomous market-observation path. A verified local backup helper now creates consistent SQLite snapshots and checks integrity/schema before publishing a new backup file. Scheduled backup cadence, retention policy, broader department adoption, and physical restore drills remain follow-up work.

## Why this exists

The original `SharedLearningMemory` is process-local. Its records disappear when the process exits. `SQLiteLearningMemory` provides a durable local store for derived hypotheses, research findings, replay results, validation decisions, and provenance so departments can recover the same versioned knowledge after restart.

## Contract

- Uses SQLite transactions and optimistic `expected_version` checks to prevent stale workers overwriting newer findings.
- Persists record metadata: department, provenance, validation status, confidence, creation/update timestamps, optional TTL, and version.
- Uses wall-clock nanoseconds for stored timestamps so TTL/freshness remains meaningful after restart. Use a monotonic clock only for elapsed measurements inside a running process.
- Persists an append-only change journal; process-local subscriber callbacks are best-effort notifications and are not a cross-process event bus.
- Stores values as JSON. Unsupported objects, NaN, and Infinity are rejected instead of being silently coerced.
- Returns expired or over-age records as `stale`; it never silently promotes an unverified hypothesis.
- Does not store high-frequency market ticks. Raw events and tick streams belong in a dedicated data path; the learning memory should hold derived knowledge and references to reproducible evidence.
- Does not authorize or submit orders and is not a distributed database.
- The engine stores the learning-memory health summary in owner operational state; `order_authority` is explicitly false. Learning records stay `unverified` until a separate validation workflow updates them.

## Minimal use

```python
from PC_ENGINE.learning.sqlite_memory import SQLiteLearningMemory

with SQLiteLearningMemory("PC_ENGINE/data/learning/sovereign-learning.sqlite3") as memory:
    record = memory.put(
        key="temporal.btc-usdt.binance-bingx",
        value={"net_edge_bps": 1.2, "sample_count": 250},
        department="analysis",
        provenance="replay:run-2026-10-20-001",
        status="testing",
        confidence=0.55,
        ttl_ms=60 * 60 * 1000,
    )
```

## Verified local backup

Use `backup_learning_memory(source_path, destination_path)` from `PC_ENGINE.learning.memory_backup` to create a snapshot. An explicit operator CLI is also available from the repository root:

```powershell
python -m PC_ENGINE.learning.memory_backup backup --source "owners/my-owner/learning/sovereign-learning.sqlite3" --destination "backups/sovereign-learning-2026-11-05.sqlite3"
python -m PC_ENGINE.learning.memory_backup verify --backup "backups/sovereign-learning-2026-11-05.sqlite3"
python -m PC_ENGINE.learning.memory_backup restore --backup "backups/sovereign-learning-2026-11-05.sqlite3" --destination "recovery/sovereign-learning.sqlite3"
```

CLI output is machine-readable JSON. Verification exits non-zero for missing or degraded backups. Restore always requires a separate destination and never switches the running engine to that copy.

The Python API remains available for embedding in controlled maintenance workflows:

```python
from PC_ENGINE.learning.memory_backup import backup_learning_memory

backup_learning_memory(
    "owners/my-owner/learning/sovereign-learning.sqlite3",
    "backups/sovereign-learning-2026-10-28.sqlite3",
)
```

The helper uses SQLite's online backup API, so the source may remain open and use WAL mode. Before exposing the destination, it runs `PRAGMA integrity_check` and verifies that both `learning_records` and `learning_events` exist. Publication uses an atomic same-filesystem hard link and refuses to overwrite an existing destination. Each new backup also receives a no-overwrite JSON manifest with its filename, byte size, creation time and SHA-256 checksum. Verification checks the manifest and checksum before accepting the SQLite database; modified backups are marked degraded and cannot be restored through this helper. Older backups without manifests remain readable as `legacy_unverified`, without cryptographic integrity provenance. Keep backups in a private owner-controlled directory with appropriate filesystem permissions; this helper does not encrypt backups, schedule them, rotate old copies, or upload them anywhere.

Recovery validation should open the backup with `SQLiteLearningMemory` and verify expected record keys, versions, provenance, statuses and event history before treating it as a usable recovery point. Keep the original database unchanged until the restored copy has been verified. A backup is not a substitute for an independently tested restore procedure.

By default, `SovereignEngine` opens `owners/<owner-id>/learning/sovereign-learning.sqlite3` through `OwnerContext.private_path`; `learning_memory.enabled` can disable it, and `learning_memory.path` can select another owner-private relative path. The same store instance is passed to the autonomous research worker, so new market observations are durably recorded as `unverified` records. A failed memory write is counted and exposed in the worker snapshot without crashing the engine loop. The SQLite connection stays open across ordinary `stop()`/`start()` cycles. The terminal `SovereignEngine.close()` method stops and joins producers before closing it; `PC_ENGINE/main.py` calls this in a `finally` block when the server exits. Do not call `close()` while the engine is expected to restart.

## Remaining operational work

- Define a bounded backup cadence and retention/rotation policy based on available disk space.
- Add backup age/health reporting to runtime operational state without exposing private learning payloads.
- Exercise restore on a separate copy and document a safe operator runbook.
- Keep a Windows installer lifecycle smoke test that installs v1, upgrades in place to v2 using the same AppId and install directory, launches the upgraded PAPER engine and checks health, then uninstalls; a pre-seeded stable per-user vault marker is SHA-256 checked after initial install, upgrade and uninstall. This validates preservation without deleting, migrating or auto-restoring user data.
- Keep a restart-continuity regression that reinitializes the vault and reopens the SQLite store, checking record versions and append-only event history.
- Exercise abrupt process termination after a committed SQLite write (without `close()` or interpreter cleanup), then reopen from a fresh process and verify both the record and append-only event journal. This proves only committed local SQLite data survives that controlled crash point; it does not prove storage-device failure resilience or cross-process write coordination.
- Validate multi-process writers/recovery and onboard additional departments deliberately.

## Validation boundary

This adapter improves persistence and conflict handling; it does not prove that a market hypothesis is correct or profitable. A finding must still pass data-quality checks, replay without look-ahead, realistic costs/latency, out-of-sample validation, and independent risk review. Stale, missing, or unverified evidence must not enable Rapid-Bet or live execution.


## PAPER collector durable records

The PAPER market-state collector shares the engine's owner-private SQLite connection. It persists the latest derived state-signature aggregates, state-outcome aggregates and evidence-learning snapshot. Keys are stable per learning dimension, so a repeated identical result is a no-op while a changed result advances the record version and append-only event journal. All such records are stored as `unverified` with zero confidence until a separate validation workflow acts; the collector does not promote evidence, authorize orders, change mode or own the SQLite connection. Existing JSONL files remain available as operational/export artifacts and are not silently removed.


## First-install backup retention and recovery policy

The first PAPER installation uses an operator-controlled backup process. Automatic pruning is deliberately disabled until a physical restore drill has succeeded on the target Windows machine.

Recommended initial retention once the operator has validated restore:
- Keep the 7 most recent daily backups.
- Keep 4 weekly checkpoints and 3 monthly checkpoints.
- Keep at least 2 independently verified restore points at all times.
- Never delete the only known-good backup, a backup currently being verified, or the last backup created before an upgrade.
- Do not overwrite an existing backup filename. Create a new timestamped destination and verify its manifest/checksum before considering it usable.
- Before any rotation, verify the newest backup and at least one older restore point. If verification fails, stop rotation and preserve all existing copies.
- Keep backups in a private owner-controlled directory. The backup helper does not encrypt, upload or replicate data; maintain a separate protected copy using an independently approved storage process if off-device disaster recovery is required.

During initial acceptance, retain all existing backups and do not enable automatic cleanup. The retention schedule is an operator policy, not an implemented scheduler. Disk-space pressure must be handled by the operator after verifying recoverability; VST must not silently delete Learning Vault history.

## First-install recovery and escalation procedure

If backup verification reports `degraded`, `missing`, or an unexpected manifest/checksum result:
1. Do not restore that backup and do not delete or replace the active Learning Vault.
2. Preserve the original database, manifest and diagnostic evidence without modifying them.
3. Stop further maintenance/rotation. If the engine is running and database integrity is in doubt, use the normal authenticated graceful stop; do not kill worker processes or manually delete SQLite/WAL/SHM files.
4. Create a fresh backup to a new, non-existing destination only after the source is stable, then run `verify` and retain both the failed evidence and the new result.
5. Restore only to a separate, non-existing destination. Open the restored copy with the SQLite adapter and verify expected record keys, versions, provenance, statuses and append-only event history before any controlled recovery decision.
6. Record the VST commit SHA, Windows build, UTC timestamp, exact command, exit code and sanitized error summary.

For a first-install support/evidence bundle, collect:
- The read-only report generated by `scripts/diagnose_installed_windows.ps1`.
- The collector health snapshot at `%LOCALAPPDATA%\\VazaoSovereignTrader\\data\\radar\\market_data_health.json`, if present.
- The backup verification JSON output and the relevant manifest (never the Learning Vault database itself).
- Relevant sanitized error excerpts and the exact VST commit/artifact SHA-256 values.

Review every file before sharing. Never include `config.local.json`, `VST_LOCAL_TOKEN`, exchange credentials, private keys, the Learning Vault database, raw account data or unredacted environment dumps. The diagnostic helper is designed to omit secrets, but the operator must still review its output and any additional files. If the issue involves possible data corruption or credential exposure, preserve evidence and escalate to the repository owner before attempting repair.

This procedure is an operator runbook; it does not imply that VST currently creates or uploads a support ZIP automatically.
