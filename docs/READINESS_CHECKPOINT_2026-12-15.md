# VST — authoritative readiness checkpoint (15 December 2026)

This addendum supersedes the repository/PR/CI status in earlier sections of `docs/FIRST_INSTALL_PAPER_READINESS_PLAN.md` where those sections describe a pre-#619 main SHA or PR #619 as open. Historical records remain historical.

## Repository state

- Repository: `AndreVazao/VazaoSovereignTrader`
- Main SHA: `7724350bd658e908f45e23bcb30bbbc12d5786b2`
- PR #619: merged on 14 December 2026 at 17:01:59 UTC.
- PR #618: merged.
- Open pull requests: none at the time of this checkpoint.
- Branches observed: `main` and the merged development branch `feat/windows-paper-physical-acceptance-checkpoint-2026-12-14`.
- No release was present in the supplied 15 December audit. CI artifacts are not public signed releases.
- Main protection remains disabled; issue #605 is open. No repository governance setting was changed.

## Exact-main CI evidence

The following workflows completed successfully for exact main SHA `7724350bd658e908f45e23bcb30bbbc12d5786b2`:

| Workflow | Run | Result |
|---|---:|---|
| Python tests | 49342447943 | SUCCESS — 2,020 passed, 6 intentional skips, 101 subtests passed |
| Windows EXE + Installer | 49342447959 | SUCCESS — EXE and installer jobs passed |
| PAPER smoke | Not triggered | Not validated on this SHA |
| Linux connector sandbox | Not triggered | Not validated on this SHA |
| Android APK | Not triggered | Not validated on this SHA |

The six Python skips are platform/job-specific: packaged CPython runtime, two Bubblewrap tests, native Windows DPAPI test, Linux connector launcher, and Windows PowerShell fixtures executed in the dedicated Windows workflow. A skip is not itself a pass; the corresponding dedicated workflow coverage must be tracked separately.

## Windows CI artifacts

From Windows run `49342447959`:

- Installer archive artifact ID: `16788391094`
- Installer ZIP SHA-256: `228f2d380114347e6769e6e3617a618f3d484c0fc7bbfe73e124eeadf5e736d7`
- Installer executable SHA-256 reported by the audit: `3D240AC7DE11BFD65A63802E14AE8B0D383B892ABB83D6B282113B6862953551`
- Portable EXE artifact ID: `16785960753`

These are CI artifacts, not a signed/public production release. The merged physical-acceptance script currently pins **baseline commit `17a5bc94017bf7969d2a8dbc34fab7964207d4c8`** and **installer SHA-256 `CC46F47069B30A8BD107CE849C47BDE75A41B0937D01B1426BB80DCBDF2E8C11`**, with filename `VazaoSovereignTrader-Setup-2026.11.1.exe`. These are the #618-era baseline values, not the new installer from run `49342447959`. The script rejects a different baseline SHA, filename or installer hash. Do not substitute the 15 December artifact automatically. Any baseline change requires a deliberate, reviewed checkpoint update, new exact artifact/hash evidence and corresponding orchestrator/test changes.

## Physical acceptance contract

The PowerShell 5.1 orchestrator is an operator-driven experiment. CI validation does not mean it has been run on the target PC.

Target: Windows 10 Home build 19045, approximately 2 CPU cores and 3 GB RAM, no dedicated GPU expected.

Entry gates and session safeguards documented by the merged orchestrator include:

- Physical RAM minimum: 2.5 GiB.
- Available RAM before installation: at least 512 MiB.
- During the PAPER session: 450 MiB available RAM is a monitoring target, **not a hard stop threshold**. The orchestrator records samples and hard-fails below 300 MiB for six consecutive 10-second samples (60 seconds). The pre-install/post-install gate remains a separate 512 MiB minimum.
- Backup-volume capacity must cover the source inventory plus 2 GiB; post-install free disk must remain at least 2 GiB.
- Exact baseline installer provenance and SHA-256 must match the pinned checkpoint.
- Read-only inventory and verified backup precede installation.
- External checkouts, untracked files, and downloaded artifacts outside the two managed application/data roots require separate inventory and SHA-256 backup or explicit confirmation that no such roots exist.
- PAPER mode, observational Radar, real execution disabled, auto-promotion disabled, loopback-only API, no exchange credentials.
- No Windows service, scheduled task, Startup entry, unattended restart, or forced process termination.
- The API host remains available for local control while the PAPER engine is stopped; restart uses authenticated `POST /start` on the same host.
- Public Market Data supervisor lifecycle is tested separately from the API host and must report fresh health for the current start.
- Final state requires engine OFF, zero active VST workers, and no new autostart behavior.

The historical target-PC readings were approximately 656 MB free RAM at idle and 446 MB under load. They are historical observations, not current measurements. The script records the 450 MiB sustained-session target as an operational objective, but does not fail solely because a sample is below 450 MiB; its hard memory stop is below 300 MiB for six consecutive 10-second samples. The prior ~446 MB under-load observation is slightly below the target, so it warrants close monitoring but is not, by itself, a failed gate. The separate pre-install/post-install floor is 512 MiB. Do not lower either hard gate to force acceptance.

## Remaining first-install acceptance

Issue #560 remains open. The following still require actual target-machine evidence:

1. Read-only inventory and SHA-256-verified backup of managed and external VST data.
2. Manual installation using only the pinned baseline installer, after all entry gates and explicit operator approval.
3. PAPER session with public market data; record CPU, available RAM, private working set, disk use, data freshness and cadence.
4. Provider outage, recovery and supervisor health freshness.
5. Cooperative engine/supervisor stop, restart on the same API host, and confirmation of zero active workers.
6. Manual reboot check confirming no service, scheduled task, Startup entry or unattended restart.
7. Independent Learning Vault backup, manifest/hash verification, restore to a new destination, SQLite integrity check, and record/event continuity.
8. Preserve all evidence and failures; do not clear a persisted financial safety latch to force a restart.
9. Keep automatic retention pruning disabled until the independent physical restore drill succeeds.

Do not infer physical acceptance from Windows CI installer lifecycle tests.

## Other outstanding work

- Issue #605: enable main protection/ruleset and required checks through repository administration. This is not a code change and was not modified by this checkpoint.
- Connector production security: the public registry still does not have the complete production OS-enforced filesystem and egress sandbox boundary. Do not activate untrusted third-party connectors.
- Linux: dedicated sandbox/release validation must be triggered and assessed against the current code when relevant.
- Android: refresh/build and device acceptance remain outstanding.
- LAN/remote connectivity and longitudinal research/learning evidence remain outstanding.
- Release signing, provenance and public release publication remain outstanding.

## Safety and decision

VST remains PAPER-only. No private exchange credentials, LIVE mode, real orders, transfers, automatic promotion, third-party connector production activation, autostart or unattended restart is authorized.

**Decision: NOT READY to declare first-install acceptance or operational release.** The main CI evidence establishes hosted Python and Windows packaging validation only. Physical Windows acceptance, independent Learning Vault restore, and the formal release gates remain open.

This addendum records status as of 15 December 2026 and must be superseded by a new dated checkpoint when the exact main SHA or acceptance evidence changes.
