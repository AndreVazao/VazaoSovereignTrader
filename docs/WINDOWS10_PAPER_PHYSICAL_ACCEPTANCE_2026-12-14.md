# Windows 10 PAPER Physical Acceptance Checkpoint — 2026-12-14

## Purpose and authority boundary

This checkpoint prepares the first physical acceptance on the target Windows 10 PC (approximately 3 GB RAM). The only permitted operating mode is PAPER with public/read-only market data. This checkpoint provides no unattended boot execution. The Windows workflow is fully green on exact baseline SHA only for the pinned baseline run; that result is not evidence of physical acceptance. This document does not authorize LIVE/REAL, exchange credentials, real orders, transfers, automatic promotion, unattended boot execution, or a merge.

The installer must remain manual-first. The operator may approve one controlled install/start session after the pre-install inventory and backup gates pass. Reboot must leave VST stopped; the operator starts it again explicitly after checking status. Do not add a Windows service, scheduled task, startup folder entry, or restart-on-failure policy during first acceptance.

## Verified GitHub baseline

- Repository: `AndreVazao/VazaoSovereignTrader`
- Default branch: `main`
- Baseline commit: `17a5bc94017bf7969d2a8dbc34fab7964207d4c8`
- Baseline short SHA: `17a5bc9`
- PR #618 merged by repository owner at 2026-12-14 11:00:30 UTC; merge commit is the baseline above.
- Open PR count observed: 0.
- Open issues observed: #605 (main protection/required CI) and #560 (PAPER collector shutdown/resource budgets).
- User-reported local suite at checkpoint: 1983 passed / 7 skipped. E1–E4 reported demonstrated in isolated PAPER. These are recorded as operator-supplied evidence, not re-executed by this document.

### CI evidence for baseline

- Python tests run: [49270884389](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/49270884389) — completed success.
- Trading engine PAPER smoke: [49270884336](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/49270884336) — completed success.
- Windows EXE workflow: [49270884265](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/49270884265) — both `build-exe` and `build-installer` completed success, including install → upgrade → PAPER launch/health → uninstall and Learning Vault SHA-256 preservation.
- The Windows workflow was fully green on the exact baseline SHA. The hosted install lifecycle proves CI behavior, not physical acceptance on the target Windows 10 PC.

## Exact release artefact — release gate (must be filled from CI, never guessed)

Expected installer filename from the workflow: `VazaoSovereignTrader-Setup-2026.11.1.exe`.

- Workflow run: `49270884265`
- Required head SHA: `17a5bc94017bf7969d2a8dbc34fab7964207d4c8`
- Installer artifact name: `vazaosovereigntrader-windows-installer`
- Installer artifact ID: `16743129537`.
- Installer file SHA-256 from the successful CI install/upgrade/launch/health/uninstall job: `CC46F47069B30A8BD107CE849C47BDE75A41B0937D01B1426BB80DCBDF2E8C11` (uppercase hexadecimal; compare case-insensitively).
- EXE ZIP artifact name: `vazaosovereigntrader-windows`
- EXE ZIP artifact ID observed: `16743330805`
- EXE ZIP artifact is not a substitute for the signed-off installer executable.
- No release/tag was present at baseline inspection.

**Physical-install source rule:** use only the pinned baseline installer artifact above from main run `49270884265` / SHA `17a5bc94`, not the newer PR #619 CI installer artifact. The PR artifact validates the upgrade workflow; it is not the installer pinned by the physical-acceptance script.

Do not install until the workflow run is completed successfully, the installer artifact belongs to the exact baseline SHA, the exact installer filename is identified, and SHA-256 is recorded independently from the downloaded file. Compare the local hash with the CI-produced hash before execution. If any value is missing or differs, stop (FAIL).

## First-install acceptance sequence

### Gate 0 — target readiness

Record Windows edition/build, architecture, CPU model/logical cores, physical RAM, free disk, available RAM, power state, and current VST processes. Confirm Windows 10 and at least 2.5 GiB physical RAM. This lower bound intentionally accommodates nominal 3 GB PCs whose WMI-reported usable total can be below 3 GiB; the independent available-RAM and sustained pressure gates remain mandatory. Close memory-heavy applications. Do not disable Defender, firewall, TLS, or Windows security controls to make installation pass.

### Gate 1 — read-only pre-install inventory

Run the packaged diagnostic helper only if it exists; before installation use a separate read-only inventory. Record:
- Existing VST installation paths, executable versions, sizes and SHA-256.
- Existing config files and their SHA-256; do not copy secret values into the report.
- Existing VST processes, PIDs, working set and private bytes.
- Scheduled tasks/services/startup entries whose names or executable paths identify VST.
- Existing persistent data and Learning Vault file inventory, sizes, timestamps and SHA-256.
- Available disk and RAM.

Inventory must not start/stop processes, change config, create tasks, or read/export exchange secrets. If an old install or vault is found, preserve it until a verified backup exists.

### Gate 2 — verified backup before any mutation

Create a timestamped backup outside the application install directory and outside the live vault directory. Include the Learning Vault database and its SQLite WAL/SHM companions if present, plus the operator's local configuration and user-owned VST data needed for rollback. Use the SQLite backup API for a consistent database snapshot where supported; do not copy a live SQLite database file alone while writes may be in progress.

For every backup file, record relative path, byte size and SHA-256 in a manifest. Verify the copied database with SQLite `PRAGMA integrity_check` and expected schema/tables. Re-hash the backup after verification. Never overwrite an earlier backup. Do not delete the source. If the vault cannot be safely quiesced or backed up, abort installation (FAIL).

### Gate 3 — installer integrity and installation

Verify the exact installer filename, source workflow run, head SHA and SHA-256. Run the user-local installer; no administrator elevation unless the installer explicitly requires it and a separate decision is made. Do not use silent unattended installation for the physical first run. Confirm that installation:
- installs under `%LOCALAPPDATA%\\VazaoSovereignTrader`;
- preserves existing local config and user data;
- does not launch VST;
- does not create VST scheduled tasks or startup entries;
- does not delete or relocate the separate Learning Vault.

Re-run inventory and compare. Any unexpected task, service, startup entry, process, config mutation or vault hash change is FAIL and triggers rollback.

### Gate 4 — PAPER configuration verification

Before start, validate the installed `config\\config.local.json`:
- `mode = PAPER`;
- `radar.observational_only = true` (or fail-closed equivalent);
- `autonomous_execution.allow_real = false`;
- `autonomous_execution.auto_promote_real = false`;
- any REAL/fast-path authorization remains disabled;
- no exchange API key/secret/passphrase is present or required;
- local API binds only to loopback (127.0.0.1), not LAN/WAN;
- no proxy or custom CA secrets are written into diagnostics.

Public market data must be unauthenticated/read-only. If config cannot be proven PAPER-only, do not launch.

Generate/preserve only the local VST control token with the packaged helper. It is not an exchange credential; never put its value in logs, reports, screenshots or GitHub.

### Gate 5 — controlled start and PAPER session

Start the installed engine explicitly as the Windows user. Read the API port from `server.port`; prove the loopback port is free only before the initial API-host launch. For the same-host restart, verify the retained host responds and reports engine OFF before authenticated `POST /start`; do not test for a free port on restart. Verify the complete `GET /health` body (`service=VazaoSovereignTrader`, `mode=PAPER`, `engine_running=true`) on initial start and restart, not merely HTTP 200. Verify that no REAL execution path or order submission is attempted.

Keep the first acceptance session bounded: 30 minutes initially, then extend only if all resource and data-quality gates remain PASS. Record UTC start/end, process tree, data timestamps, venue/symbol health, collector request counts, polling cadence, errors, skipped symbols and resource samples.

### Resource budget for ~3 GB RAM

These are conservative acceptance ceilings, not claims about measured current performance. The pre-install available-RAM floor is 512 MiB; the session targets >=450 MiB and hard-fails below 300 MiB for 60 seconds:
- VST total private bytes (engine plus its VST workers): target <= 700 MiB; hard FAIL at > 900 MiB sustained for 5 minutes.
- System available physical RAM: keep >= 450 MiB; FAIL if below 300 MiB for 60 seconds or Windows begins paging heavily/unresponsive.
- VST CPU: target <= 25% of total machine capacity averaged over 5 minutes; investigate > 40% for 5 minutes; FAIL > 70% for 60 seconds or material desktop starvation.
- No unbounded worker/process growth; process count and private bytes must stabilize after warm-up.
- Disk: preserve at least 2 GiB free before starting and no uncontrolled log/database growth.
- Use the adaptive resource manager's detected budget and collector's configured limits; do not override safety caps to force throughput.

### Cadence and learning evidence

D4 is accepted as a known throughput limitation for this first physical installation. Keep venue × symbol requests serial and bounded; do not introduce unsafe parallelism. Measure actual observed cadence rather than promising a fixed rate:
- capture timestamp intervals per venue/symbol and OHLCV timeframe;
- distinguish requested, completed, stale, rejected and skipped samples;
- report median, p95 and worst interval over the session;
- record rate-limit responses, timeouts, retries and venue health transitions;
- confirm no data is presented as fresh when stale/missing.

Learning must be evidence-driven and PAPER-only. Record database row/event counts before and after the session, accepted/rejected evidence counts, provenance, model/champion changes and persistence across a controlled restart. No simulated profitability claim is a real return. Do not permit a learning update to alter execution authority, mode, risk limits or promote REAL.

### Stop, restart and reboot

The API host remains alive after engine stop to support local status and same-host restart. Only engine workers and the separately launched public Market Data supervisor are stopped cooperatively. No window-close fallback is permitted.

- Stop via authenticated `POST /stop` using the configured local VST token in the `X-Token` header (never record the token), then invoke `stop_market_data_service.ps1` on both stop cycles.
- If authenticated `POST /stop` does not confirm OFF, STOPPED and zero workers within the configured shutdown budget, record FAIL and retain the API host for local control. Do not call `CloseMainWindow()` and never force-kill.
- PASS only when shutdown reports OFF, zero active workers, elapsed time within configured budget, and no new writes after stop.
- Restart manually once; confirm PAPER mode and vault continuity. A persistent financial safety latch must remain latched; operational no-data HOLD must not become a financial latch.
- Reboot test: ensure no VST process starts automatically after Windows login. Verify no VST scheduled task/service/startup entry. The operator may manually start after reboot and re-check PAPER status.
- Do not install/enable `install_windows_autostart.ps1` during this checkpoint.

### Learning Vault backup/restore drill

Before restore, stop all VST writers and verify zero active workers. Preserve the current vault as a separate rollback copy. Verify backup manifest SHA-256 and SQLite integrity/schema. Restore only to a separate, new, empty staging destination that is not the live vault. Verify integrity and expected record/event counts there, and re-hash restored files against the manifest. This drill must never replace or write into the live vault. Any live-vault replacement is a separate recovery procedure requiring separate explicit owner approval, a verified rollback copy and all writers stopped.

### PASS / FAIL

PASS requires all of the following:
1. Exact installer SHA-256 matches the CI output for the exact main SHA and fully successful Windows workflow.
2. Pre-install inventory and verified backup manifest exist before install.
3. Installer leaves no VST process/task/service/startup entry and preserves config/vault.
4. PAPER configuration is proven before start; no exchange credentials or real orders.
5. Health/status confirm PAPER; data quality is explicit and HOLD is fail-closed.
6. 30-minute session completes within memory/CPU/disk budgets without worker leaks.
7. Actual cadence, stale-data behavior and learning evidence are captured.
8. Graceful stop, manual restart, reboot-without-autostart and Learning Vault backup/restore drill pass.
9. Rollback procedure is tested or fully executable without deleting the user's vault.

Any failed, missing, ambiguous or unmeasured gate is FAIL / NO-GO. Do not merge this PR and do not install on the target PC until the release artefact gate is complete and the user explicitly approves the physical installation.

## Rollback

1. Stop VST gracefully and verify no VST workers remain. If shutdown cannot be confirmed, do not remove binaries or touch the vault.
2. Uninstall only the application binaries using the matching uninstaller. Do not delete `%LOCALAPPDATA%\\VazaoSovereignTraderData\\vault`, user data or backups.
3. Restore the pre-install config and data from the verified backup only after checking its manifest and hashes. Keep the original backup immutable.
4. Reinstall the previous known-good package only if its own provenance/hash is verified; otherwise leave VST stopped.
5. Re-run read-only inventory and confirm no VST startup task/service/process remains and vault SHA-256 matches the chosen recovery point.

## Windows PowerShell 5.1 orchestrator

Entry point: `scripts/windows_paper_physical_acceptance.ps1`. It requires an interactive first approval, exact installer filename and SHA-256, exact baseline SHA, Windows 10, minimum 2.5 GiB RAM/free disk, read-only inventory, no existing VST writers/autostart, a unique timestamped backup with SHA-256 manifest, a second install confirmation, explicit PAPER/observational-only/loopback config with recursive credential-value scanning (allowing `*_env` references only), health-body validation, configured-port availability checks, bounded resource samples, at least three cadence intervals updated during the session with final mtime age <=30 seconds, authenticated graceful stop and manual restart/health. It writes redacted JSON evidence and stops fail-closed. It never deletes data, kills a process, creates a service/task/startup entry, enables autostart, or enables LIVE. The backup is a byte-preserving copy of the stopped user's VST install/data roots; the operator must separately perform the documented SQLite integrity/restore drill before full physical sign-off.

The orchestrator only writes evidence after the first explicit operator approval. Empty backups produce a valid `[]` JSON manifest and pass only when the source inventory is also empty. The orchestrator reports `PASS_WITH_REBOOT_CHECK_PENDING` rather than claiming a reboot test. The operator must reboot manually, confirm VST did not start, and record that evidence; the automation deliberately does not schedule a post-reboot action. The script must be parsed/executed under Windows PowerShell 5.1 in CI. The physical PC test remains separate.

## Final checkpoint status

- Baseline SHA: `17a5bc94017bf7969d2a8dbc34fab7964207d4c8`.
- Full Windows installer CI: PASS — run `49270884265`, both jobs successful on exact SHA.
- Exact installer artifact ID/SHA-256: recorded above; artifact `16743129537`, installer hash `CC46F47069B30A8BD107CE849C47BDE75A41B0937D01B1426BB80DCBDF2E8C11`.
- Physical Windows 10 acceptance: NOT RUN. The orchestrator is implemented but has not been run on the target PC.
- Merge: NOT AUTHORIZED; this PR must remain Draft until explicit approval.


## Engine state versus API host process

The installed EXE hosts both the Flask control API and the PAPER engine, but `POST /stop` stops the engine/workers rather than terminating the Flask API host. The API remains available and reports `engine_status=OFF` and `engine_running=false`. A controlled restart uses authenticated `POST /start` on that same API host. Do not expect the EXE process to exit, call `CloseMainWindow`, or launch a second copy on the occupied loopback port.

The physical acceptance sequence therefore finishes with the API host intentionally retained for local status/control, the engine OFF, and zero active VST worker processes. The operator performs the reboot check manually and confirms that no process starts automatically after login. The script does not force-terminate the API host or any worker.

The API start call is only made after the installed configuration has been positively verified as PAPER, observational-only, with real execution and automatic promotion disabled, and the API bound to loopback. A persisted financial safety latch is never cleared to make restart pass.


## Pre-install memory, disk and external-backup gates

- Physical RAM must be at least 2.5 GiB.
- Available RAM before and after installation must be at least 512 MiB. This floor is based on the target PC's historical ~656 MiB idle/~446 MiB under-load readings; the session targets >=450 MiB and hard-fails below 300 MiB for 60 seconds. Record the actual idle measurement. The separate 2 GiB requirement is free disk, not available RAM.
- The destination volume must be a local fixed disk with free space greater than the full measured backup size plus 2 GiB headroom. After installation, at least 2 GiB must remain free on the system drive before the engine starts.
- The automated backup covers the installed app and persistent-data roots under LOCALAPPDATA. A custom `VST_VAULT_PATH` outside the data root, or any junction/symlink within either backup root, is rejected before mutation. Source checkouts, untracked repository files and downloaded CI artifacts outside those roots require a separate SHA-256 backup and explicit operator acknowledgement.
- The packaged token helper creates/preserves only VST_LOCAL_TOKEN after separate approval. The value is inherited by the child API process but never recorded in evidence.


## Public Market Data supervisor lifecycle

The acceptance script starts the packaged `VazaoSovereignTrader-MarketDataService.exe` manually after the engine is PAPER-ready. It waits for the supervisor health file to report `RUNNING`, all workers running with fresh heartbeats, and public-only/no-order flags. The session samples the worker health continuously and measures cadence from the market-data worker's heartbeat file.

After each engine stop, the script requests cooperative supervisor shutdown through the installed stop helper and waits for both `status=STOPPED` and supervisor process exit. The restart cycle starts the engine through authenticated `POST /start`, starts the supervisor again manually, validates its workers, and stops it again. The API host remains available for local control while the engine and supervisor workers are OFF.

No Windows service, scheduled task, Startup entry, unattended restart or force-kill is used.


The supervisor's `market_data_service_health.json` timestamp must be newer than the corresponding manual process start. Stale health files from a previous run cannot satisfy the new RUNNING or STOPPED gates.


### Resource and install entry gates
The controlled experiment may begin only after pre-install checks pass: Windows 10, at least 2.5 GiB physical RAM, at least 512 MiB available RAM, no existing VST processes/autostart, verified backup capacity and SHA-256 backup, supported Learning Vault path, exact installer provenance/hash, and separate interactive `INSTALL PAPER` confirmation. These gates authorize only the experiment; they do not authorize merge or operational release.

The installer is copied to a unique controlled evidence staging directory, re-hashed, marked read-only and held open with read sharing while the process is launched. The engine is not started until the post-install inventory confirms at least 512 MiB available RAM and 2 GiB free on the system drive. Evidence staging and report names include millisecond timestamps so a failed run can be retried without overwriting prior evidence.
