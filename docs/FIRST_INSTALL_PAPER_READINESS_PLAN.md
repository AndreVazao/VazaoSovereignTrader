# VST First Install Readiness Plan

**Status (14 December 2026):** PR #617 HEAD `5dfbe1fa444cc3901dad4474a39abf6da4721461` has successful exact-head Python, PAPER and Windows EXE/Installer CI; independent review and physical Windows 10 acceptance remain pending  
**Target:** first installable PAPER-only build before 25 December 2026  
**Scope:** Windows 10 first installation, public market data, PAPER operation and real-machine acceptance  
**Out of scope for this milestone:** LIVE trading, private exchange credentials, third-party connector activation and production connector supervisor deployment.

## 1. Release objective

Declare the first VST build ready for installation only when the exact release commit has passed the required CI workflows, produces identifiable Windows EXE and installer artifacts, preserves PAPER-only safety, and has a documented first-run/diagnostic procedure.

A green hosted CI run is necessary but is not physical acceptance. The target Windows 10 machine must still be tested.

## 2. Definition of done — first installable PAPER release

### A. Source and integration
- [x] Review PR #613 and PR #614 as one dependency sequence; owner-approved and integrated as `5b30180c3b6049c95ca20f6e7ec694a319f9f61b` and `f3bafde4c4fdb538e3aa639937153e17e2a9553e`. The integration review was owner authorization, not an independent GitHub review submission.
- [ ] Resolve all release-blocking review findings and ensure no accidental changes to unrelated products or branches.
- [ ] Keep changes on feature branches/PRs; do not write directly to main.
- [ ] Freeze a release candidate SHA before building the final artifacts.

### B. PAPER safety and engine operation
- [ ] Confirm PAPER is the effective mode on first install and after restart.
- [ ] Confirm real execution and automatic promotion to LIVE are disabled in code, configuration defaults and packaged runtime.
- [ ] Confirm no real order, transfer or withdrawal path is reachable in this milestone.
- [ ] Exercise start, status, pause/stop, restart and clean shutdown.
- [ ] Confirm radar and engine status remain observational and consistent during normal operation and data-provider failures.
- [ ] Confirm errors fail closed and do not silently change mode or permissions.

### C. Public market data
- [ ] Validate unauthenticated public market-data paths for supported venues.
- [ ] Validate ticker, OHLCV, order book and trades; validate derivatives endpoints only where native support is advertised.
- [ ] Test malformed, stale, missing, non-finite and oversized responses.
- [ ] Test rate limiting, reconnect/backoff and provider outage behavior.
- [ ] Confirm no API keys, private account methods, raw provider payloads or credentials are required or exposed.
- [ ] Confirm data collection can be disabled and does not prevent the core PAPER application from starting.

### D. Learning Vault and persistence
- [ ] Validate SQLite initialization, read/write, restart continuity and concurrent access expectations.
- [ ] Validate backup creation, manifest/checksum verification and restore to a new destination.
- [ ] Confirm restore never overwrites the active database automatically.
- [x] Close snapshot descriptor-cleanup and bounded-copy issues in `memory_backup.py`; adversarial tests cover tempfile creation failure, `fdopen` failure and source growth beyond the copy limit.
- [x] Document backup locations, initial retention policy, recovery steps and known limitations in `docs/DURABLE_LEARNING_MEMORY.md`; automatic pruning remains disabled pending physical restore acceptance.
- [x] Run corruption, symlink, hard-link, replacement/TOCTOU and malformed-manifest tests in the Python suite.

### E. Windows package and installation
- [x] Pass Python, PAPER smoke, Linux sandbox and Windows EXE/installer workflows on exact latest code-bearing SHA `f3bafde4c4fdb538e3aa639937153e17e2a9553e` (run IDs and artifact provenance in the authoritative 11 December checkpoint below).
- [x] Validate EXE startup and packaged runtime imports in Windows CI smoke test.
- [x] Windows CI installer smoke passed previous-version install, upgrade, launch, health check, uninstall and Learning Vault preservation.
- [x] Confirm diagnostic PowerShell helper syntax and Windows PowerShell 5.1 helper parsing in Windows CI.
- [x] Record current Windows artifact IDs, sizes, SHA-256 checksums, workflow run ID and expiration date below.
- [ ] Do not describe CI artifacts as a signed/public production release unless signing and release publication are independently verified.

### F. Target-machine acceptance
- [ ] Install on the actual Windows 10 Home build 19045 machine.
- [ ] Capture the packaged read-only diagnostic report before and after a representative PAPER session.
- [ ] Confirm CPU, RAM, private working set and disk usage stay within practical limits for the approximately 2-core / 3-GB target.
- [ ] Verify health endpoint, radar/data service, logs and persistence after reboot.
- [ ] Test operation with public data disabled and with a provider unavailable.
- [ ] Confirm no credentials are needed for the initial test.
- [ ] Record failures and machine evidence; fix only release-blocking defects before retesting.

### G. Operator documentation
- [x] Windows install/upgrade/uninstall guide (`docs/WINDOWS_ONE_CLICK_INSTALL.md`).
- [x] First-run PAPER checklist and explicit statement that no LIVE trading is enabled (`docs/QUICKSTART_WINDOWS.md`, `docs/WINDOWS_ONE_CLICK_INSTALL.md`).
- [x] How to start, stop, inspect status and collect diagnostics (`docs/QUICKSTART_WINDOWS.md`, `docs/WINDOWS_ONE_CLICK_INSTALL.md`).
- [x] Backup and restore instructions, including an operator-controlled retention/rotation policy (`docs/DURABLE_LEARNING_MEMORY.md`).
- [x] Document known limitations and a sanitized evidence/escalation procedure in `docs/DURABLE_LEARNING_MEMORY.md`; verify it against the real installed report during physical acceptance.
- [x] Exact validated code SHA and artifact checksums recorded below.

## 3. Explicitly deferred — must not block first PAPER installation

These remain security/release blockers for third-party connector production activation, not for the public-data PAPER test milestone:
- ConnectorRegistry still executing adapters in-process until a production supervisor boundary is integrated.
- Linux Bubblewrap launcher and signed launch attestation are not yet integrated into the production registry/launch path.
- OS-enforced connector egress allowlists and immutable verification-to-execution identity are incomplete.
- Production trust-root provisioning/rotation and Windows protected-state parity are incomplete.
- Windows connector isolation does not yet have Linux security parity.
- Third-party connectors remain unreviewed/unapproved/unregistered/non-executable.
- Private exchange onboarding and LIVE trading remain disabled.

No item above may be silently treated as completed. They require a separate security milestone and explicit owner approval.

## 4. Current known baseline (9 December 2026)

Repository: `AndreVazao/VazaoSovereignTrader`

- Main last observed: `f6de2bc87b86f808c17e3f9158b3afc91ddc428a`; this readiness work has not modified main.
- PR #613: `feat/provider-discovery-catalog-2026-12-04`, Draft; head `a68bf2013b13543e389e21c3de967930d2584e85`, based on main.
- PR #614: `feat/final-install-readiness-manifest-binding-2026-12-06`, Draft; validated checkpoint `d4cac7f886ca601557ed870d78585c2a95690a12`, based on PR #613. This checkpoint includes the validated diagnostic privacy patch and Learning Vault hardening.
- All four required workflows passed on the exact checkpoint SHA `d4cac7f886ca601557ed870d78585c2a95690a12`:
  - Python tests run `48234654965` — success.
  - Trading engine PAPER lifecycle run `48234655021` — success.
  - Connector sandbox Linux run `48234655001` — success.
  - Windows EXE and installer run `48234654896` — both `build-exe` and `build-installer` jobs succeeded.
- Windows EXE artifact:
  - ID: `16252206352`
  - Size: 65,859,458 bytes
  - SHA-256: `8159384ecef0875a08a4d7e89a051e08f531dc99ea727d865d8402f8151de834`
  - Expires: 9 March 2027, 05:15:42 UTC
- Windows installer artifact:
  - ID: `16251183658`
  - Size: 283,406,483 bytes
  - SHA-256: `4618de23e8608f0b93b0eed5719fe6f21e17829e0b02ebbe49f5d97ba01893b9`
  - Expires: 9 March 2027, 05:15:42 UTC
- Both are GitHub Actions artifacts, not signed/public production releases. They were built from the exact checkpoint SHA above.
- The Windows workflow passed native DPAPI, Windows PowerShell 5.1 helper parsing, EXE build/smoke, previous-version installer build, upgrade, install, launch, health check, uninstall and Learning Vault preservation.
- The Python workflow includes the Learning Vault snapshot hardening: safe descriptor cleanup, bounded copying during source growth, strict manifest validation, stable snapshots and restore source revalidation. Adversarial tests passed in the prior code-bearing validation; the checkpoint workflows passed again.
- The diagnostic privacy patch is included in the checkpoint: the report omits the configured server bind address and checks token presence without exporting token values.
- The five expected platform-specific skips and their exact node IDs/reasons remain listed below. Dedicated Linux/Windows workflows passed their platform-specific checks.
- Issue #560 remains open only for physical target-PC acceptance. Earlier code changes and installed-supervisor CI cover bounded public-request timeouts, cooperative cancellation, retained worker references, restart/recovery and Learning Vault shutdown ordering. Actual RAM headroom, representative public-data collection and stop timing on the target Windows 10 machine remain unverified.
- Issue #605 remains open: GitHub reports `main.protected=false` and no active ruleset. This is a repository-settings action for the owner; no protection settings were changed.
- PR #613 and #614 remain Draft and have no submitted human review. They must be reviewed as one dependency sequence before merge.
- No exchange credentials, private exchange onboarding, connector activation or LIVE execution were used or enabled.

### Remaining first-install gates

1. Review PR #613/#614 as one dependency sequence and resolve all blocking findings.
2. Before physical installation, perform a read-only inventory and verified SHA-256 backup of the existing checkout, configuration, Learning Vault, artifacts and untracked files.
3. Install on target Windows 10 Home build 19045; capture the packaged diagnostic report before/after a representative PAPER session.
4. Verify CPU/RAM/private working set/disk headroom, public-data freshness/outage recovery, stop/restart/reboot and Learning Vault continuity.
5. Finalize backup retention/rotation and the escalation/report-bundle procedure.
6. Record exact target-machine evidence and issue the first-install PAPER decision. Do not label CI artifacts a signed/public release.



### Latest documentation HEAD — 9 December 2026

The latest documentation update is commit `77bbb9de51899b3fcd5b8db0d6543c2bd9f5e0b6`. It adds:
- Operator-controlled Learning Vault backup retention (7 daily, 4 weekly, 3 monthly checkpoints) after restore validation.
- A minimum of two independently verified restore points.
- No automatic pruning during first-install acceptance.
- A corruption/degraded-backup response and sanitized evidence/escalation procedure.
- Explicit warning that the support bundle is assembled manually; VST does not automatically create or upload a ZIP.

The exact-SHA workflow validation for this new documentation HEAD is pending. The previous HEAD `987b81fa96744d919abb3d366b9a19e2e3e3f6ab` passed all four required workflows. Its Windows artifacts remain:
- EXE ZIP artifact `16260868273`, 65,859,414 bytes, SHA-256 `d95c869b17aaa88d54d830bfbf5483b3acff3310e90213217e19d7d81c613f37`.
- Installer ZIP artifact `16260358322`, 283,406,051 bytes, SHA-256 `da1a3d4ccad84bdcbe67c7f0ab3724003b8d503152afd98388e9062d980cca60`.
- Both expire 9 March 2027 and are CI artifacts, not signed/public releases.

Do not use these artifacts as the final candidate if the documentation HEAD or any subsequent code HEAD has not itself passed the required workflows. Rebuild and record artifacts from the final exact release SHA.

## 5. Skip accounting — policy

A skipped test is not a passed test. For each skipped test, record:
1. exact pytest node ID;
2. skip reason;
3. whether the skip is expected for that runner;
4. which dedicated workflow/platform executes the test instead;
5. whether the test is relevant to first-install PAPER readiness.

The five exact skip node IDs and reasons from the 8 December run are recorded in section 4. They are expected for the generic Linux Python runner; platform-specific workflows provide the corresponding Windows/Linux integration coverage. Tests must not be deleted merely to reduce the skip count.

## 6. Execution order and release gates

1. **Stabilize current PR chain:** finish current exact-SHA CI, review Learning Vault snapshot edge cases, and document actual skip reasons.
2. **Close PAPER release blockers:** verify engine lifecycle, public-data failure handling, persistence and Windows packaging.
3. **Build release candidate:** run all required workflows on one exact SHA and collect artifact checksums.
4. **Install on target PC:** execute first-run and resource diagnostics; no credentials and no LIVE access.
5. **PAPER acceptance period:** run representative sessions, inspect logs, data continuity, resource use and recovery.
6. **Declare first installable/testable release:** only after gates 1–5 have evidence and all critical/high release defects are closed.
7. **Separate future security milestone:** connector supervisor, trust-root lifecycle, OS egress enforcement, Windows/Linux isolation parity and any future private-provider onboarding.

## 7. Release decision record

Do not mark the release complete based only on PR merge, green CI, or artifact generation. The final decision must reference:
- release commit SHA;
- PRs and merge commits;
- workflow run IDs and conclusions;
- EXE/installer artifact IDs and SHA-256;
- target Windows build and diagnostic report timestamp;
- PAPER acceptance results;
- outstanding known limitations and explicit approval.



## 7. Authoritative post-integration checkpoint — 9 December 2026, 14:01 UTC

This section supersedes the earlier PR/main status snapshots in Section 4. Historical SHA and artifact records above remain historical evidence only.

- PR #613 was squash-merged into `main` as `5b30180c3b6049c95ca20f6e7ec694a319f9f61b`.
- PR #614 was subsequently squash-merged into `main` as `f3bafde4c4fdb538e3aa639937153e17e2a9553e`.
- The current `main` HEAD is `f3bafde4c4fdb538e3aa639937153e17e2a9553e`.
- PR #614 merge was performed only after the exact PR head `3d52b5c3ce743b39169eb86aedea4f820b698f5f` passed the required hosted checks:
  - Python tests run `48302148495` — success.
  - PAPER lifecycle and safety run `48302126122` — success.
  - Connector sandbox Linux run `48302148401` — success.
  - Windows EXE workflow run `48302148699` — success; both `build-exe` and `build-installer` jobs passed.
- Windows EXE artifact from that exact PR head:
  - ID: `16284812193`
  - Size: 65,858,255 bytes
  - SHA-256: `6903bef99e5e2bb521e2882fbcdbf7e2faae2acf5fb1d5adb9a68870d46b1d78`
  - Expires: 9 March 2027, 12:29:41 UTC.
- Windows installer artifact from that exact PR head:
  - ID: `16283963475`
  - Size: 283,405,933 bytes
  - SHA-256: `655a0e49919ab34b93f182f466d7e0f8234b4e70e5b42baf527da91b2e4cf83d`
  - Expires: 9 March 2027, 12:29:41 UTC.
- These are GitHub Actions CI artifacts, not signed/public production releases. They were built and tested from PR head `3d52b5c3...`; they are not yet artifacts built from the merged main SHA. Rebuild on the exact final release SHA before distribution.
- The owner explicitly approved the security review/integration of PRs #613 and #614. GitHub contains no formal independent review submission on PR #614; owner authorization is not represented as an independent reviewer approval.
- The private-use product intent is documented in `docs/PRODUCT_INTENT_PRIVATE_USE.md`. VST remains primarily for the owner and family; no marketplace/commercial distribution is authorised.
- The repository's post-merge push workflow runs have not yet been confirmed by this checkpoint. Verify current `main` CI before declaring the merged SHA green.
- Physical Windows 10 Home build 19045 acceptance remains outstanding. Hosted CI does not prove target-PC RAM headroom, real public-data operation, reboot continuity or physical Learning Vault recovery.

### Remaining first-install gates after PR integration

1. Confirm all required workflows on merged `main` SHA `f3bafde4...`; build fresh EXE/installer artifacts from that exact SHA.
2. Before physical installation, perform a read-only inventory and verified SHA-256 backup of the existing checkout, configuration, Learning Vault, artifacts and untracked files.
3. Install on target Windows 10 Home build 19045; capture the packaged diagnostic report before and after a representative PAPER session.
4. Verify CPU/RAM/private working set/disk headroom, public-data freshness/outage recovery, stop/restart/reboot and Learning Vault continuity.
5. Verify the backup/restore runbook against the actual installed environment. Keep automatic pruning disabled until a physical restore drill succeeds.
6. Record exact target-machine evidence and issue the first-install PAPER decision. Do not label CI artifacts a signed/public release.

## 8. Authoritative checkpoint — 10 December 2026, 07:05 UTC

This section supersedes all earlier status snapshots in this document. Earlier sections remain as historical records where explicitly dated; their old PR states, SHAs and artifact references must not be used as current release status.

### Repository and integration state

- Current `main`: `bb577a4797da564bfd1ee39cf67c375ab8fb6fe7`.
- PR #613 was merged as `5b30180c3b6049c95ca20f6e7ec694a319f9f61b`.
- PR #614 was merged as `f3bafde4c4fdb538e3aa639937153e17e2a9553e`.
- PR #615 (documentation-only readiness update) was merged as `bb577a4797da564bfd1ee39cf67c375ab8fb6fe7`.
- A fresh GitHub query on this checkpoint found no open pull requests.
- The latest commit is documentation-only. The latest code-bearing commit remains `f3bafde4c4fdb538e3aa639937153e17e2a9553e`.
- The five existing platform-specific pytest skips remain intentional; do not delete them to reduce the skip count.

### Exact hosted CI evidence for the code-bearing commit

All four required push workflows completed successfully on `f3bafde4c4fdb538e3aa639937153e17e2a9553e`:

| Workflow | Run ID | Result |
|---|---:|---|
| Python tests | 48318821813 | success |
| Trading engine PAPER smoke | 48318821060 | success |
| Connector sandbox Linux | 48318820969 | success |
| Windows EXE | 48318820899 | success; EXE and installer jobs passed |

Python reported 1,931 passed, 5 skipped and 101 subtests. The documentation-only merge `bb577a4` did not trigger these path-filtered workflows; do not claim that CI ran on that documentation SHA.

### Windows CI artifacts from the validated code-bearing commit

These artifacts were produced by Windows workflow run `48318820899`, from code commit `f3bafde4...`:

- EXE ZIP: artifact `16292289574`, 65,855,113 bytes, SHA-256 `96afaeaada39d09c07d3783865c4f857dd61e72f6be0e1f71962c489309a4b6e`.
- Installer ZIP: artifact `16292818609`, 283,408,642 bytes, SHA-256 `d9935510eecabc96383138bcc73447f6fbf097b2012aecee2f2d2c0909485e63`.
- Workflow: https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/48318820899
- These are CI artifacts, not signed/public production releases. They are associated with the validated runtime code in `f3bafde4...`, not a rebuild from the documentation-only `bb577a4...` SHA. Rebuild from the exact release candidate before distribution.

### Release decision

**Status: NOT YET READY FOR PHYSICAL FIRST INSTALL ACCEPTANCE.**

Hosted code validation and Windows packaging are green. The remaining release blocker is evidence from the actual target Windows 10 Home build 19045 machine:

1. Back up the existing checkout, configuration, Learning Vault, artifacts and untracked files; verify hashes before installation.
2. Install manually without autostart, exchange credentials or LIVE capability.
3. Capture the packaged read-only diagnostic report before and after a representative PAPER session.
4. Verify CPU, RAM, private working set and disk headroom on the approximately 2-core / 3-GB machine.
5. Exercise public market-data freshness, provider outage/recovery, stop, restart and reboot continuity.
6. Verify Learning Vault backup and restore to a new destination; keep automatic pruning disabled until the physical restore drill succeeds.
7. Record the machine evidence and make an explicit first-install PAPER decision.

The five platform-specific skipped tests are not the current release blocker. The production connector supervisor, OS-enforced egress controls, private exchange onboarding and LIVE trading remain explicitly deferred and disabled; none is a prerequisite for the first public-data PAPER installation.

No branch protection settings were changed. No third-party connector has been activated. VST remains private/local-first for the owner and family.



## 9. Authoritative checkpoint — 11 December 2026, 05:05 UTC

This section supersedes the repository/PR status statements in earlier sections. Historical test and artifact records remain historical and must retain their original SHA provenance.

### Current GitHub state

- `main` remains at `bb577a4797da564bfd1ee39cf67c375ab8fb6fe7`.
- PR #616 remains open and Draft: https://github.com/AndreVazao/VazaoSovereignTrader/pull/616
- Its branch is `docs/authoritative-first-install-checkpoint-2026-12-10` and contains documentation-only changes to this readiness plan; no runtime code is changed.
- No pull-request workflow runs have been recorded for the current documentation branch. Do not describe this PR head as having fresh CI validation. The four successful required workflows remain attached to the latest code-bearing commit `f3bafde4c4fdb538e3aa639937153e17e2a9553e`, not to this documentation branch.
- The manual CodeRabbit `/review` request is present as a PR comment, but GitHub currently records zero submitted reviews and zero inline review threads. CodeRabbit review is therefore pending, not complete.
- The Vercel deployment is a documentation preview only; it is not a backend, Windows installer or runtime test.

### Current release gate

The first-install PAPER release remains **not ready for physical acceptance** until the target Windows 10 Home build 19045 has been backed up, installed and exercised under the documented PAPER-only procedure. The existing CI artifacts remain historical CI artifacts and must not be represented as signed/public releases or as a physical-machine acceptance result.

No merge is authorized by this checkpoint. Keep PR #616 in Draft pending review and explicit owner approval. Do not change branch protection, activate third-party connectors, add private exchange credentials, enable LIVE, or enable automatic startup as part of this documentation task.



## 10. Authoritative checkpoint — 12 December 2026, 20:05 UTC

This checkpoint supersedes earlier repository, PR, workflow and artifact status snapshots. Historical records remain valid only for their recorded SHAs.

### Repository and PR state
- `main` remains at `12cc88ec6f741bce3d76dbcee57992fa118b70b2`, the merge commit for documentation-only PR #616.
- PR #617, `fix(radar): enforce ticker timestamp quality`, remains OPEN and Draft: https://github.com/AndreVazao/VazaoSovereignTrader/pull/617.
- Validated code-bearing PR head: `9034ea3736d9c35683b8e364fe6d941aea016d13`.
- PR #617 changes five files: Radar temporal-quality logic, PAPER collector filtering, regression tests and Radar timing/data-quality documentation. No runtime change has been merged to main.
- No independent CodeRabbit review or inline review threads are recorded. The CodeRabbit bot explicitly reports that the Draft PR was not reviewed automatically.

### Exact hosted validation for code head 9034ea37
All three relevant workflows completed successfully on the exact code-bearing head:
| Workflow | Run ID | Result |
|---|---:|---|
| Python tests | 49018018300 | success — 1,936 passed, 5 intentional skips, 101 subtests passed |
| Trading Engine PAPER smoke | 49018018297 | success — 82 tests passed; compileall passed |
| Windows EXE and Installer | 49018018333 | success — both build-exe and build-installer jobs passed |

The five Python skips remain the known platform-specific skips listed in this plan. No skips were removed.

### Windows CI artifacts from run 49018018333
- EXE ZIP: artifact ID `16634953897`, 65,995,043 bytes, SHA-256 `49b69fb5e319326492ea6db80b50e2a08bfecde29ec8fb405645ad03a1c7cf9d`.
- Installer ZIP: artifact ID `16636172137`, 365,571,799 bytes, SHA-256 `9061695786e41750cf6308a28a16c7ef085a8cd5784039b83aa76bd232ea13f1`.
- Both artifacts were produced from code head `9034ea37...`; they are GitHub Actions artifacts, not signed/public production releases.
- The Windows workflow passed previous-version installation, upgrade, launch, health check, uninstall and Learning Vault preservation smoke tests. These are hosted Windows runner results, not physical target-PC acceptance.

### PR #617 scope and safety
- Rejects malformed, non-finite and fractional ticker timestamps.
- Compares source timestamp progression with local monotonic receive intervals; it does not compare exchange timestamp epochs to the PC wall clock.
- Excludes stale/ahead observations and excessive receive-time gaps from derived pressure and lead/lag calculations.
- Filters observation-only Radar prices before the PAPER collector selects ticker prices.
- Keeps the monotonic receive marker in memory only and omits it from persisted JSONL.
- Public market-data reads only. PAPER-only posture unchanged; no private exchange credentials, order execution, LIVE mode or third-party connector activation.

### Release decision
**NOT READY for physical first installation.** PR #617 has green hosted validation but remains Draft pending independent review and explicit owner approval. Main has not been modified by this PR. Target Windows 10 Home build 19045 acceptance, real resource measurements, provider outage/recovery, reboot continuity and physical Learning Vault restore remain outstanding. Keep automatic retention pruning disabled until a physical restore drill succeeds.


## 11. Authoritative checkpoint — 13 December 2026, 12:20 UTC

This checkpoint supersedes earlier statements about the current PR #617 head, its workflow status and Windows artifacts. Earlier sections remain historical evidence only for their recorded SHAs.

### Repository and pull request
- main remains at 12cc88ec6f741bce3d76dbcee57992fa118b70b2; this PR has not changed main.
- PR #617 remains OPEN, Draft and mergeable, based on main.
- Branch: fix/radar-ticker-temporal-quality-2026-12-11.
- Exact current PR HEAD: 527f928420012dac38b88e1ff00c014565ffdc54.
- Six files are changed. Runtime code's latest code-bearing commit remains 9034ea3736d9c35683b8e364fe6d941aea016d13; the current HEAD also includes readiness/documentation updates.
- No merge is authorized by this checkpoint. Keep the PR in Draft pending independent review and explicit owner approval.

### Exact hosted CI on current HEAD 527f9284
All three relevant workflows completed successfully on the exact current PR HEAD:
| Workflow | Run ID | Result |
|---|---:|---|
| Python tests | 49042969553 | success — 1,936 passed, 5 intentional skips, 101 subtests passed |
| Trading engine PAPER smoke | 49042969554 | success — 82 tests passed; compileall passed |
| Windows EXE and Installer | 49042969567 | success — both build-exe and build-installer jobs passed |

The Windows installer job completed the previous-version installer build, upgrade installer build, install/upgrade/launch/health/uninstall and Learning Vault preservation smoke test, then uploaded the artifact. The five Python skips remain platform-specific and intentional. The Linux connector sandbox workflow was not triggered by this PR's changed paths and is not claimed as validated on this HEAD. Vercel is not counted as a code test.

### Current Windows CI artifacts
Produced by Windows workflow run 49042969567 from current PR HEAD 527f9284:
- EXE ZIP: artifact ID 16646351093, 65,992,843 bytes, SHA-256 74e29918e6d7a971be3108097847c0fb6ac19c2c14377eaa008a3e7f39b9dc44.
- Installer ZIP: artifact ID 16645824469, 365,502,624 bytes, SHA-256 056b09b81db07f2ce6fe839c0ae139c2eae34a208630a89ed595c1bad4751cad.
- Both artifacts expire on 12 March 2027 at 23:57:26 UTC.
- These are GitHub Actions CI artifacts, not signed or publicly released production installers. Hosted Windows success is not physical acceptance on the target Windows 10 Home build 19045 machine.

### Review state
- The owner posted /review on 12 December. CodeRabbit's bot response says Draft PRs are not automatically reviewed by default.
- As of this checkpoint, GitHub records zero submitted reviews and zero inline review threads. The request is not evidence that a review was completed.
- The owner also posted a CI provenance refresh and requested correction of the stale checkpoint text. This section and the PR description now record the current evidence.

### First-install decision
NOT READY for physical first installation. Remaining gates include independent code review, backup of the actual target machine, Windows 10 physical install, constrained-memory/resource measurements, a representative local PAPER session, provider outage/recovery, stop/restart/reboot continuity, and an independent Learning Vault restore to a new destination. Keep automatic retention pruning disabled until physical restore succeeds.

PAPER-only remains mandatory. No private exchange credentials, LIVE trading, third-party connector activation, automatic startup or unattended restart is authorized by this checkpoint. Branch protection remains unchanged.


## 12. Authoritative checkpoint — 13 December 2026, 15:32 UTC

This checkpoint supersedes the earlier current-head status in Section 11. Section 11 remains historical evidence for the pre-hardening code head 9034ea37 and its CI run.

### Current branch and code change
- main remains at 12cc88ec6f741bce3d76dbcee57992fa118b70b2; no changes have been made to main.
- PR #617 remains OPEN and Draft, based on main. Current runtime code HEAD: 9fa94d563fc4c88e8a0a0b9c68a04262ffccad63.
- A manual code review found that Python bool values can convert to floats; True therefore could be interpreted as timestamp 1 ms. The Radar parser now explicitly rejects boolean ticker timestamps before numeric conversion.
- Regression test added: test_boolean_exchange_timestamp_is_rejected. Code commit b3ae9c97ef7ec8d1311da1a85606a9daddffcb6e; test commit 9fa94d563fc4c88e8a0a0b9c68a04262ffccad63.
- The change is limited to malformed timestamp validation. Public-data-only and PAPER-only boundaries are unchanged.

### CI for exact runtime code HEAD 9fa94d56
| Workflow/job | Run ID | Current result |
|---|---:|---|
| Python tests | 49127717464 | SUCCESS — 1,937 passed, 5 intentional skips, 101 subtests passed |
| Trading engine PAPER smoke | 49127717493 | SUCCESS — 82 passed; compileall passed |
| Windows EXE job | 49127717538 | SUCCESS — EXE build, smoke test and artifact upload passed |
| Windows Installer job | 49127717538 | IN PROGRESS at checkpoint — previous-version installer build still running; upgrade and lifecycle/preservation smoke tests pending |

### Current EXE artifact
- Artifact ID 16681358516; 65,994,241 bytes; SHA-256 242debb94798dff82682bdefa31d0dad1717a2aec219b799f144c0c31da3cb2f.
- Produced by run 49127717538 from runtime code HEAD 9fa94d56. It is a CI artifact, not a signed/public production release.
- No installer artifact from this run was available at checkpoint time.

### Review and release gate
- GitHub still records zero submitted reviews and zero inline review threads. The CodeRabbit response says Draft PRs are not automatically reviewed; the owner's /review comment did not create a review submission.
- No physical Windows 10 Home build 19045 acceptance is claimed. Backup, resource headroom, representative local PAPER operation, outage/recovery, stop/restart/reboot continuity and independent Learning Vault restore remain outstanding.
- Keep PR #617 in Draft. No merge is authorized by this checkpoint. PAPER-only remains mandatory; no private credentials, LIVE, connector activation, automatic startup or unattended restart is authorized.


## 13. Authoritative checkpoint — 13 December 2026, 21:40 UTC

This checkpoint supersedes Sections 11 and 12 for current PR #617 status and artifact provenance. Those sections remain historical records.

### Repository and PR state
- Main remains at `12cc88ec6f741bce3d76dbcee57992fa118b70b2`; no PR #617 changes have been integrated.
- PR #617 remains OPEN, Draft and mergeable. Branch: `fix/radar-ticker-temporal-quality-2026-12-11`.
- Exact PR HEAD: `44cbff25d628fda133485bea2ad2a0aaabc4b45c`. The latest code-bearing commit remains `9fa94d563fc4c88e8a0a0b9c68a04262ffccad63`; HEAD `44cbff25` adds documentation only.
- Six files changed. No submitted reviews and no inline review threads are recorded. The owner’s `/review` comment did not create an independent review submission.
- No merge is authorized by this checkpoint. Keep the PR Draft pending independent review and explicit owner approval.

### CI on exact PR HEAD 44cbff25
All three relevant workflows completed successfully on this exact HEAD:
| Workflow | Run ID | Result |
|---|---:|---|
| Python tests | 49128041300 | SUCCESS — 1,937 passed, 5 intentional skips, 101 subtests passed |
| Trading engine PAPER smoke | 49128041217 | SUCCESS — 82 passed; compileall passed |
| Windows EXE and Installer | 49128041303 | SUCCESS — both build-exe and build-installer jobs passed |

Windows job `151124366336` completed PowerShell helper validation, native DPAPI validation, constrained-memory policy validation, connector worker OS resource boundary validation, adaptive resource sampling, EXE build and smoke test. Installer job `151124366533` completed previous-version installer build, upgrade installer build, install/upgrade/launch/health/uninstall and Learning Vault preservation smoke test, then uploaded the installer artifact.

The five platform-specific pytest skips remain intentional and unchanged. Linux connector sandbox workflow was not triggered by this PR's paths and is not claimed as validated on this HEAD. Vercel is not counted as a code test.

### Windows CI artifacts from run 49128041303
- EXE ZIP: artifact ID `16681823301`, 65,994,107 bytes; GitHub artifact archive digest `sha256:ade664621db095a720750ebe8e17629a5ad75ec8adabd3a71936d4bcd65f5219`.
- Installer ZIP: artifact ID `16682760696`, 365,529,797 bytes; GitHub artifact archive digest `sha256:c2f4b26b928ebde4ea2594b5ab60d4c043800e1b9550d837e505ac13ed3382e7`.
- Both artifacts were produced from exact PR HEAD `44cbff25` and expire on 13 March 2027 at 15:29:55 UTC.
- These digests identify the uploaded ZIP artifact archives, not the inner EXE or installer binaries. They are CI artifacts, not signed or publicly released production packages.

### First-install decision
**NOT READY for physical first installation.** Hosted Python, PAPER and Windows packaging validation are green, but independent code review and physical Windows 10 Home build 19045 acceptance remain outstanding. Required physical evidence includes a verified backup, manual install without autostart, resource measurements, representative public-data PAPER session, provider outage/recovery, stop/restart/reboot continuity and independent Learning Vault restore to a new destination. Keep automatic retention pruning disabled until physical restore succeeds.

PAPER-only remains mandatory. No private exchange credentials, LIVE trading, third-party connector activation, automatic startup or unattended restart is authorized. Branch protection remains unchanged.


## 14. Authoritative checkpoint — 14 December 2026, 06:45 UTC

This checkpoint supersedes Sections 11–13 for current repository, PR, CI and release status. Earlier sections remain historical evidence for their recorded SHAs only.

### Repository and PR
- `main`: `12cc88ec6f741bce3d76dbcee57992fa118b70b2`; the latest main commit is the documentation-only merge of PR #616.
- PR #617 remains OPEN and Draft, based on the current main. Branch: `fix/radar-ticker-temporal-quality-2026-12-11`.
- Exact PR HEAD: `5dfbe1fa444cc3901dad4474a39abf6da4721461`.
- GitHub reports `mergeable=true`, `mergeable_state=clean`; this is not approval to merge.
- GitHub records zero submitted reviews and zero inline review threads. The existing `/review` comment did not create an independent review.
- The PR changes six files. Its runtime code-bearing commit remains `9fa94d563fc4c88e8a0a0b9c68a04262ffccad63`; later commits in the PR are documentation-only.

### Exact hosted CI on HEAD 5dfbe1fa
All relevant runs below were queried against the exact PR HEAD and completed successfully:
| Workflow | Run ID | Result |
|---|---:|---|
| Python tests | 49167182584 | SUCCESS — 1,937 passed, 5 intentional platform skips, 101 subtests |
| Trading Engine PAPER smoke | 49167182500 | SUCCESS — 82 passed; engine modules compiled |
| Windows EXE and Installer | 49167182512 | SUCCESS — both jobs passed |

The Windows EXE job passed PowerShell helper/token validation, native DPAPI CurrentUser vault checks, constrained-memory PAPER policy tests, connector-worker OS resource-boundary tests, adaptive resource sampling, EXE build and EXE health smoke. The installer job passed previous-version installation, in-place upgrade, PAPER health, uninstall, Learning Vault SHA-256 preservation and installed market-data supervisor lifecycle: start/RUNNING/STOPPED/restart/DEGRADED on slow workers/cooperative recovery/STOPPED.

Windows artifacts from run 49167182512:
- EXE ZIP artifact ID `16698098638`, 65,990,837 bytes; archive SHA-256 `82f4fe5965641017a6c3a9c5345852b89d3118b42793d51eaeaf0fe8fb0b7c57`.
- Installer ZIP artifact ID `16698294767`, 365,556,343 bytes; archive SHA-256 `ae6a263fe15ea00f87accc822acdd24a67030bc8e9147dd06cd16c94dfc42b0b`.
- Both expire 13 March 2027 at 21:37:16 UTC. Digests identify ZIP archives, not the inner EXE or installer binaries. These are CI artifacts, not signed/public production releases.

The Linux connector sandbox workflow was not triggered by this PR's changed paths and is not claimed as validated on this HEAD. Vercel is not counted as a code test.

### Physical acceptance — still NOT DONE
The following remain unverified on the target Windows 10 Home build 19045 / approximately 3 GB RAM machine:
1. Read-only pre-install inventory and verified SHA-256 backup of checkout, configuration, Learning Vault, artifacts and untracked files.
2. Manual installation with autostart disabled.
3. Representative public-data PAPER session with CPU, RAM, private working set and disk measurements.
4. Provider freshness, outage and recovery behavior on the actual machine.
5. Graceful stop, restart and continuity after a manual reboot.
6. Independent Learning Vault backup and restore to a new destination, with hashes and database integrity verified.

Hosted CI does not substitute for these physical results. Keep automatic retention pruning disabled until the independent physical restore drill succeeds.

### Release and safety decision
**NOT READY for operational first installation.** Independent review of PR #617 and all physical acceptance gates remain pending. No merge is authorized by this checkpoint.

PAPER-only remains mandatory. No LIVE mode, private exchange credentials, real orders, transfers, third-party connector activation, autostart or unattended restart is authorized. Do not modify the physical PC until the owner is present and the read-only inventory and backup procedure is explicitly started.


## 15. Authoritative checkpoint — 14 December 2026, PR #618 integrated / PR #619 active

This checkpoint supersedes Sections 9–14 for the repository baseline, active first-install work and current release decision. Earlier sections remain historical evidence for their recorded SHAs only.

### Repository baseline after PR #618
- `main`: `17a5bc94017bf7969d2a8dbc34fab7964207d4c8`; PR #618 was merged at 2026-12-14 11:00:30 UTC.
- The merged work includes isolated venue preflight, bounded PAPER diagnostics, Radar recovery, data-degradation/financial-safe-mode separation, persistent financial safety latch, authenticated proxy and custom CA support, proxy-secret redaction, and healthy-provider routing.
- Python, PAPER and Windows baseline workflows succeeded on that exact main SHA. The associated installer SHA is pinned in the PR #619 checkpoint document; it must not be reused for a different build.

### PR #619 — Windows PAPER physical acceptance
- PR #619 is OPEN and Draft, based on the main SHA above. No merge is authorized.
- Branch: `feat/windows-paper-physical-acceptance-checkpoint-2026-12-14`.
- The PowerShell 5.1 orchestrator is an operator-driven install and measurement tool. It verifies baseline/installer provenance, inventories existing files and startup entries, creates a SHA-256 verified backup, enforces PAPER/observational-only/loopback configuration and rejects credential values.
- Physical RAM minimum: 2.5 GiB. The pre-install and post-install available-RAM floor is 512 MiB, aligned with the target Windows 10 PC's historical ~656 MiB idle/~446 MiB under-load measurements. During the bounded PAPER session, target available RAM is >=450 MiB; the hard ceiling is below 300 MiB for six consecutive 10-second samples. The separate disk gate requires at least 2 GiB of free space after installation and source-bytes-plus-2-GiB headroom on the backup volume.
- **Engine and API host are different lifecycle objects.** `POST /stop` stops the engine and workers and returns the engine to OFF/STOPPED; it does not stop Flask's local API host. The correct restart is authenticated `POST /start` on that same host. The orchestrator must not wait for the host EXE to exit, call `CloseMainWindow`, or start a second host on the same port.
- The expected final state after the second stop is engine OFF, zero active VST workers, and the local API host retained for local status/control. The owner performs the reboot check manually; no service, scheduled task, Startup entry, unattended restart or forced termination is permitted.
- A PAPER engine restart can be blocked by a persisted financial safety latch; that is a valid fail-closed result, not a reason to clear the latch.

### CI and review status
- Code-bearing HEAD `1c61c84b8e89c20caa77da9de186c2941f17f590`; current PR HEAD `5df4a358fe469864cc8fb3c8d57a780ad8c4e8ba` is a docs-only descendant:
  - Python run [49297317069](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/49297317069) — SUCCESS: 2,018 passed, 6 intentional platform/job skips, 101 subtests passed.
  - Windows run [49297316930](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/49297316930) — SUCCESS: PowerShell 5.1 parse and acceptance fixtures, DPAPI, constrained-memory PAPER policy, connector worker OS resource boundaries, adaptive resource sampling, EXE build/smoke, previous-version installer build, upgrade installer build, install/upgrade/launch/health/uninstall and Learning Vault SHA-256 preservation.
  - EXE CI ZIP artifact ID `16754918758`, 66,009,605 bytes, SHA-256 `c9784e6cf4f8666e99ce4cee4662f4c199fc09c2f4158fcc00c38d73b1f040ba`.
  - Installer CI ZIP artifact ID `16759685591`, 365,588,466 bytes, SHA-256 `0e23fdb558e29b36cecac745c4c013e8fb25173e2c28a861469551ea27f95da5`. The built installer executable in this PR run had SHA-256 `B846AD398065BC9C537324C22BAB3E496F2A59B2D2EBED621524DCCBF6F94DBF`. These are CI artifacts, not signed releases.
- The baseline main PAPER smoke remains SUCCESS on main `17a5bc94`, run [49270884336](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/49270884336); PR #619 changes the acceptance orchestrator/tests/docs, not the trading engine.
- `security/snyk`: SUCCESS on current PR HEAD `5df4a358`. Vercel's status is a deployment-rate-limit failure and is not a code test.
- CodeRabbit accepted the 512 MiB target-hardware preflight adjustment and its documentation correction is complete. All 16 original inline review threads are resolved. No human approval has been submitted. Keep PR #619 Draft.
- The physical Windows 10 acceptance remains entirely unexecuted. Do not treat hosted CI as physical acceptance.

### Learning Vault and connectors
- The Learning Vault backup utility uses SQLite Online Backup API, verifies integrity and required tables, publishes a SHA-256 manifest without overwriting an existing recovery point, and restores only to a new destination. Automated retention pruning remains disabled until a physical restore drill succeeds.
- Physical backup/restore on the target PC remains outstanding: verify the real vault, restore to a separate destination, confirm SQLite integrity, manifest/hash and record/event continuity.
- The public connector registry currently uses trusted public-market-data adapters in process. The isolated worker has CPU/memory limits but is not a full filesystem/network sandbox. The manifest-backed Linux Bubblewrap launcher is not yet wired into the production registry. Do not activate untrusted third-party connectors until OS-enforced filesystem and egress policy, trust/revocation checks and owner approval are integrated.

### Remaining first-install blockers
1. Green Python, PAPER and Windows EXE/Installer workflows on the exact final PR #619 HEAD.
2. Independent review of the final code and tests.
3. Physical Windows 10 Home build 19045 acceptance: read-only inventory, verified backup, manual install, PAPER-only session, CPU/RAM/private-byte/disk evidence, provider outage/recovery, cooperative stop/restart and manual reboot check.
4. Independent Learning Vault SQLite integrity and restore to a new destination.
5. Formal release decision and signed release artifact. CI artifacts are not public signed releases.

### Governance and safety
- Issue #560 remains open for physical acceptance on the constrained target PC.
- Issue #605 remains open. Live GitHub state reports `main.protected=false` and no repository rulesets; no governance settings were changed.
- Android APK refresh, Linux release/installer integration, remote connectivity and longitudinal research evidence remain separate unfinished workstreams.
- PAPER-only remains mandatory. No private exchange onboarding, LIVE, real orders, transfers, connector production activation, automatic promotion or unattended startup is authorized.

### Release decision
**NOT READY for merge or operational release.** The owner may begin the controlled physical-acceptance experiment only after pre-install gates pass: exact artifact provenance/hash, interactive approval, Windows 10, 2.5 GiB physical RAM, 512 MiB available RAM, no existing VST processes/autostart, sufficient backup-volume capacity, verified SHA-256 backup, supported in-root Learning Vault, and separate INSTALL PAPER approval. These entry gates do not authorize release. Merge and operational release remain blocked until the full post-install PAPER session, resource/cadence/recovery checks, cooperative stop/restart, reboot-without-autostart, independent Learning Vault restore drill, independent review and signed release requirements all pass. Keep PR #619 Draft and do not merge without explicit owner approval.


### External checkout and artifact preservation gate
The automated backup in PR #619 covers only `%LOCALAPPDATA%\VazaoSovereignTrader` and `%LOCALAPPDATA%\VazaoSovereignTraderData`. External VST source checkouts, untracked files and downloaded CI artifacts outside those roots are not silently assumed to be backed up. A custom `VST_VAULT_PATH` outside `%LOCALAPPDATA%\\VazaoSovereignTraderData` is rejected before mutation; the owner must separately back it up and migrate it into the supported data root before running this orchestrator. Before installation, the operator must separately inventory and SHA-256-backup each such location, or explicitly attest that no external roots exist. The script records that acknowledgement but does not claim to copy those external paths.

### Local token setup
The orchestrator requires the installed `scripts\ensure_windows_token.ps1` helper, asks for a separate `CONFIGURE LOCAL TOKEN` approval, preserves or creates only the per-user `VST_LOCAL_TOKEN`, and injects that value into the parent process environment only across the API-host `Start-Process` call, then restores the previous parent value immediately. The token is not an exchange credential and is never written to evidence. The API host must bind exactly to `127.0.0.1`; ambiguous `localhost`/IPv6 configurations are rejected.


### Public Market Data supervisor lifecycle
The acceptance script must manually start `VazaoSovereignTrader-MarketDataService.exe` after the PAPER engine starts, verify the supervisor health payload (`RUNNING`, all workers running/fresh, public-only flags), monitor it throughout the session, and use the packaged cooperative stop helper. The same supervisor is manually started again after the engine restart and stopped again before the final result. The API host remains alive; the supervisor and its child workers must be stopped. No Windows service, scheduled task or autostart is created.


### Supervisor health freshness
The supervisor health JSON is timestamped. Each manual supervisor start records a new UTC epoch and rejects any health snapshot older than that start, preventing a stale `STOPPED` or `RUNNING` file from satisfying startup/shutdown gates.


### Separate physical-acceptance entry gates and release gates
The script may begin the controlled installation after its pre-install gates and explicit `INSTALL PAPER` confirmation pass. This is permission to run the experiment, not evidence that the experiment succeeded. Post-install PAPER health, data cadence, resource budgets, supervisor lifecycle, engine stop/restart, manual reboot check, Learning Vault restore drill, independent review and release signing remain mandatory before merge or operational release.
