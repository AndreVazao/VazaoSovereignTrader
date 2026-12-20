# VST — authoritative readiness checkpoint (20 December 2026)

## Repository state

- Repository: `AndreVazao/VazaoSovereignTrader`.
- Default branch: `main`.
- Main SHA: `62e432baf873558a7beb3cc030615fbabccc0fca`.
- Main contains the merged documentation checkpoint PR #620. The latest code-bearing integration is PR #621, merge commit `8b6415540ca78043eda65c594302e2fc4722f3d1`.
- Branch inventory at this audit: `main` only. Open PRs before this checkpoint: none.
- GitHub branch API reports `main.protected=false`. Issue #605 remains open; repository-side enforcement is still absent.
- GitHub releases endpoint returned an empty list. CI artifacts are not signed/public releases.

## Exact-SHA CI evidence

### Latest code-bearing SHA: `8b6415540ca78043eda65c594302e2fc4722f3d1`

- Python tests run [49991754707](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/49991754707): SUCCESS — **2,020 passed, 6 skipped, 101 subtests passed**.
- Windows EXE run [49991756488](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/49991756488): SUCCESS.
  - `build-exe`: SUCCESS; PowerShell syntax, Windows PowerShell 5.1 token helper and acceptance parser, PAPER fixtures, DPAPI, resource policies, connector worker boundary, adaptive resource sampling, EXE build and smoke all passed.
  - `build-installer`: SUCCESS; previous-version install, in-place upgrade, launch/health, uninstall and Learning Vault marker preservation smoke passed.
- Python skips are explicitly platform/job-specific: packaged CPython and Bubblewrap tests (dedicated Linux job), DPAPI (Windows job), Linux launcher (dedicated Linux job), and executable PowerShell fixture (Windows job). A skip is not treated as a pass for its dedicated platform.

### Current main SHA: `62e432baf873558a7beb3cc030615fbabccc0fca`

- This is a documentation-only descendant of the code-bearing SHA above.
- No Python or Windows workflow run was returned for this exact SHA. This is consistent with the path filters in `.github/workflows/python-tests.yml` and `.github/workflows/windows-exe.yml`, which do not include the new readiness document.
- Combined status exposes only the Vercel deployment status. Vercel is not code-test evidence.
- Therefore, the latest code validation is attributed to `8b641554`; it is not misrepresented as a fresh test run on `62e432ba`.

## Windows CI artifacts from run 49991756488

- Portable Windows ZIP: artifact [17087471472](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/49991756488/artifacts/17087471472), 66,013,191 bytes, SHA-256 `d1040b7d83ad7cf5d123b4b4d04bc7ad1b38f5ef0b0c52ba3741d829a3b31a58`.
- Installer ZIP: artifact [17087754908](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/49991756488/artifacts/17087754908), 365,565,486 bytes, SHA-256 `f5973d0eeec2b7c5d1d3d707955c02d9fa74e30e2081e63fd24646b14fdcce8c`.
- Both artifacts were built from `8b641554`, remain unexpired at audit time, and expire 17 March 2027. They are hosted CI artifacts, not signed production releases.
- The physical-acceptance orchestrator still pins the approved baseline commit `17a5bc94017bf7969d2a8dbc34fab7964207d4c8` and installer SHA-256 `CC46F47069B30A8BD107CE849C47BDE75A41B0937D01B1426BB80DCBDF2E8C11`. Do not replace this baseline with a newer artifact without a separately reviewed baseline update.

## Readiness matrix

| Area | State | Evidence / remaining gate |
|---|---|---|
| Backend, API and lifecycle | AMBER | Extensive Python and Windows tests; physical host/resource validation remains |
| PAPER engine and financial safety | AMBER | Automated invariants and installer smoke; target-machine PAPER session remains |
| Public market data and Radar | AMBER | Supervisor freshness guard and fixtures integrated; physical provider outage/recovery remains |
| Adaptive runtime / Compact | AMBER | Windows resource-policy tests; actual low-memory headroom remains unmeasured |
| Learning Vault | AMBER | Preservation smoke and adversarial integrity tests; independent restore and SQLite integrity drill remain |
| Connector trust and isolation | AMBER / deferred | Metadata discovery and trust-state primitives exist; production OS-enforced filesystem/egress sandbox and immutable verification-to-execution identity remain incomplete; third-party execution stays disabled |
| Windows EXE / installer | AMBER | Exact-code-SHA CI build and lifecycle smoke passed; physical acceptance and signed release remain |
| Linux | AMBER | Dedicated Bubblewrap/launcher validation must be assessed for the release candidate; no current-main exact-SHA run established here |
| Android APK / device | AMBER | Workflow exists; no current-main exact-SHA build/device acceptance established here |
| LAN / remote connectivity | AMBER | Operational acceptance and recovery evidence remain |
| Research / learning provenance | AMBER | Existing implementation and tests; longitudinal operational evidence remains |
| Repository governance | RED | Main reports unprotected; issue #605 requires owner/admin ruleset action |
| Release signing / provenance | RED | No GitHub release; signed reproducible release not established |
| Documentation | AMBER | This checkpoint refreshes the 15 December status; older plan sections remain historical unless superseded |

## First-install acceptance — still open

Issue [#560](https://github.com/AndreVazao/VazaoSovereignTrader/issues/560) is correctly open for physical acceptance, not missing collector implementation.

The target is Windows 10 Home build 19045, approximately 2 CPU cores and 3 GB RAM, without a dedicated GPU. Remaining operator-run gates:

1. Read-only inventory of managed and external VST files, checkouts, untracked data and downloaded artifacts.
2. SHA-256-verified backup before any installation or modification.
3. Verify the pinned baseline installer filename, source commit and SHA-256; do not substitute a newer CI artifact.
4. Check the existing physical RAM, available-memory and disk entry gates without lowering thresholds.
5. Manually install only after all gates and explicit operator approval.
6. Run a representative public-data PAPER session and record CPU, available RAM, private working set, disk growth, data freshness and cadence.
7. Exercise provider outage/recovery and fresh supervisor health.
8. Verify cooperative STOP/RESTART, same API-host continuity and zero active workers.
9. Reboot manually and verify no service, scheduled task, Startup entry or unattended restart.
10. Independently back up the Learning Vault, verify manifest and hashes, restore to a new destination, run SQLite integrity checks and confirm record/event continuity.
11. Retain all evidence; keep automatic retention pruning disabled until the independent restore succeeds.

Historical target-PC readings of approximately 656 MB free RAM at idle and 446 MB under load are not current measurements. The orchestrator's 450 MiB session target is a monitoring objective; the hard low-memory stop remains below 300 MiB for six consecutive 10-second samples. The separate pre/post-install available-memory gate remains 512 MiB. Do not weaken these safeguards.

## Other global gates

- Issue [#605](https://github.com/AndreVazao/VazaoSovereignTrader/issues/605): main protection and required checks must be configured by an authorized repository administrator. This audit made no settings changes.
- Connector production execution remains disabled until OS-enforced isolation, egress control, trust-root provisioning and exact verification-to-execution binding are complete and reviewed.
- Linux sandbox/release and Android build/device validation must be tied to the exact release candidate SHA.
- LAN/remote and longitudinal learning/research acceptance remain outstanding.
- Release signing, provenance and reproducible publication remain outstanding.

## CI maintenance observation

The 17 December Python and Windows logs contain GitHub Actions warnings that actions/checkout@v4, actions/setup-python@v5 and actions/upload-artifact@v4 are being forced from Node.js 20 to Node.js 24 because Node.js 20 is deprecated. These warnings did not fail the jobs, but the workflow action versions should be reviewed and upgraded before the runner compatibility transition becomes a release risk.

## Safety and decision

VST remains PAPER-only: no private exchange credentials, LIVE mode, real orders, transfers, automatic promotion, untrusted third-party connector activation, autostart or unattended restart.

**Decision: NOT READY for physical first-install acceptance or operational release; NOT globally complete.** Hosted Python and Windows packaging evidence is positive on the exact code-bearing SHA, but physical Windows acceptance, independent Learning Vault restore, repository governance, connector security, platform validation and release gates remain open.

This document is a status checkpoint, not an authorization to install, change the baseline installer, enable connectors, or perform financial operations.
