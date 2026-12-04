# CURRENT AUTHORITATIVE HANDOFF — 2026-12-02 12:56 UTC

**Repository:** `AndreVazao/VazaoSovereignTrader` only.  
**Verified main SHA:** `efe779e075283e5cf1b5d4afde9d3b05eeb0cbe2` (commit 2026-12-02 12:51:38 UTC).  
**Latest code-bearing integration:** PR #608, resulting code commit `8f89fe256bbb84f4d08bd94ec22534b390db8a36`. PR #607 and #608 are integrated; PR #609 documentation is integrated.  
**Open PRs:** 0. **Branches:** 2 including main. The only other branch is `docs/refresh-sandbox-readiness-2026-12-02` at `cd283be3e9b20833ce746f443130b90617d68ebc`; it is 4 commits ahead / 1 behind main and has no PR. Do not reuse without reconciliation.  
**Release state:** no formal GitHub Releases. Tag `mobile-v0.4.1` points to an older commit, not current main.  
**Exact code-bearing SHA evidence:** `8f89fe256bbb84f4d08bd94ec22534b390db8a36` passed Python run [46825007573](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46825007573) (1,796 passed, 5 skipped, 101 subtests), PAPER run [46825007612](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46825007612) (82 passed), and Windows EXE + installer run [46825007639](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46825007639). Installer evidence includes previous-version install, in-place upgrade, engine health, supervisor lifecycle including DEGRADED recovery, fail-closed uninstall, successful uninstall and Learning Vault SHA-256 preservation.  
**Current-main applicable evidence:** connector sandbox Linux run [46885375896](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46885375896) passed 122 Bubblewrap/runtime tests on documentation-only main SHA `efe779e0`. Python, Windows and PAPER did not trigger because their path filters did not match; this is neither failure nor pass evidence for those workflows on `efe779e0`. Vercel is informational only.  
**Artifacts on code SHA `8f89fe25`:** [Windows portable](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46825007639/artifacts/15576817567), 65,850,607 bytes; [Windows installer](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46825007639/artifacts/15578255421), 283,416,211 bytes. These are CI artifacts, not formal releases and not physical-PC acceptance.  
**Governance:** `main.protected=false`; rulesets endpoint returned an empty list. Issue [#605](https://github.com/AndreVazao/VazaoSovereignTrader/issues/605) remains open. Do not claim branch protection.  
**Critical blockers:** third-party connectors remain disabled because production trust provisioning, immutable verification-to-execution identity, registry/supervisor integration, provider egress and Windows OS isolation are incomplete. Learning Vault backup/restore and migration recovery are not fully demonstrated. Physical Windows 10 / approximately 3 GB RAM acceptance under issue [#560](https://github.com/AndreVazao/VazaoSovereignTrader/issues/560) remains outstanding. Linux full-product distribution, Android physical release, LAN/Tailscale discovery, reproducible out-of-sample research validation and durable organization isolation also remain incomplete.

# CURRENT AUTHORITATIVE HANDOFF — 2026-12-04 06:20 UTC

**Repository:** `AndreVazao/VazaoSovereignTrader` only.  
**Verified main SHA:** `efe779e075283e5cf1b5d4afde9d3b05eeb0cbe2` (unchanged during this development cycle).  
**Open PRs:** #612 (protected runtime trust state, implementation) and #611 (this documentation synchronization). Neither has been merged.  
**PR #612 branch:** `feat/protected-runtime-trust-state-2026-12-02`; current HEAD `738f10a212767f4f89ab39240bd3c04268a17190`.  
**PR #611 branch:** `docs/authoritative-readiness-2026-12-02`; current documentation HEAD must be read from live PR metadata.  
**Release state:** no formal GitHub Release established by this checkpoint. Existing mobile tag is not a release for current main.  
**Main integrity:** no direct main edits. Main remains `efe779e...`.

## Exact-HEAD validation — PR #612

Latest code HEAD `738f10a212767f4f89ab39240bd3c04268a17190`:

- [Python — run 47280093678](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/47280093678): **1,819 passed, 5 skipped, 101 subtests passed**.
- [Connector sandbox Linux — run 47280093665](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/47280093665): **145 passed**.
- [PAPER — run 47280093762](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/47280093762): **passed**.
- [Windows EXE — run 47280093744](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/47280093744): EXE build and smoke-test job passed; installer job was still building the previous-version installer at checkpoint time. Do not classify the full Windows workflow as passed until the installer job completes.

The immediately preceding code HEAD `d26fc427fa13ae4d2c66d9afeb5a4d0ff0d3fdbe` passed all four workflows, but it predates the ancestor-path hardening in `738f10a`. Do not substitute that older evidence for the current HEAD.

## PR #612 implementation and review

The POSIX trust-state primitive now enforces canonical state, monotonic generation, append-only revocations, bounded reads/writes, exclusive locking, atomic durable replacement, and rejection of symlinks/hard links/special files. It checks every absolute directory component using `lstat`, rejects non-directory and symlink ancestors, rejects untrusted ownership and unsafe group/world-writable ancestors, and allows root-owned sticky writable directories such as `/tmp`. Relative paths and `..` traversal are rejected. Windows explicitly remains unsupported.

Four original CodeRabbit findings (workflow path filters, ancestor redirection, FIFO blocking, oversized encoded state) were corrected, answered and resolved in the PR. A further incremental CodeRabbit review was requested for HEAD `738f10a`; no new review findings are recorded at this checkpoint. This is not an independent human security approval.

## Operating invariants and blockers

- PAPER-only. No LIVE activation, real orders, transfers or withdrawals.
- Public market-data collection only; no private exchange credentials in this milestone.
- Third-party connectors remain disabled. The POSIX trust-state primitive is not yet integrated with production ConnectorRegistry or supervisor launch.
- No production trust-root provisioning/rotation, hardware-backed anti-rollback counter, immutable verification-to-execution identity, provider-specific OS-enforced egress, or independent Windows filesystem/network isolation.
- The POSIX store is not a hardware/TPM anti-rollback counter. A privileged/root attacker can roll back local disk state.
- Learning Vault backup/restore primitives and tests exist, but full migration, crash-recovery, backup-rotation and tenant-isolation drills remain incomplete.
- Physical Windows 10 low-resource acceptance, Android device acceptance, LAN/Tailscale discovery/pairing, and reproducible chronological out-of-sample research validation remain outstanding.
- `main` is not protected and no effective ruleset is confirmed. Do not change governance settings without explicit authorization.
- GitHub Actions do not prove physical PC acceptance. Vercel is informational and is not a code test.
- Do not edit `main` directly. Use reviewable branches and PRs. Keep connectors disabled until every platform-specific security gate is implemented and independently validated.
- Office Kit and DGM-MAT are separate projects and outside this repository's scope.

## Current readiness audit

See [PRODUCT_READINESS_2026-12-02.md](PRODUCT_READINESS_2026-12-02.md) for the dated readiness matrix, exact-SHA evidence, open blockers and acceptance gates. This file is the current handoff; sections below are historical records and must not be used as live repository state.

## Current operating invariants

- PAPER-only. No LIVE activation, real orders, transfers, withdrawals or financial operations.
- Public market-data collection first; no private exchange credentials in this milestone.
- Keep third-party connectors disabled until OS isolation and trust controls are integrated and independently validated on each supported platform.
- Never infer a pass from a workflow that did not trigger because of path filters.
- GitHub Actions do not prove physical Windows, Linux or Android acceptance.
- A green Vercel preview is not a code test.
- Do not edit `main` directly. Use a branch and PR; merge only after applicable exact-HEAD checks and security gates pass.
- Keep the Office Kit and other separate backends outside this repository's scope.


---

# HISTORICAL HANDOFF — 2026-11-22 12:52 UTC (superseded by the 2026-11-25 checkpoint above)

**Repository:** `AndreVazao/VazaoSovereignTrader` only.  
**Verified main:** `05d4e7c9123e29780d26b12b56fba3f20d5440e7`.  
**Active development:** [PR #578](https://github.com/AndreVazao/VazaoSovereignTrader/pull/578), branch `feat/minimal-python-runtime-closure-2026-11-20`.  
**Current PR head:** read live metadata from [PR #578](https://github.com/AndreVazao/VazaoSovereignTrader/pull/578) before acting. **Last code-bearing SHA with all four applicable workflows green:** `121b10d187b80f42625cf23ac78881fb209a2d09`. Subsequent commits in this PR changed only `docs/UNIVERSAL_CONNECTOR_RUNTIME.md` and `docs/PROJECT_CONTEXT.md`; the code workflows were not re-triggered because these paths do not match their filters. This checkpoint supersedes the historical 2026-11-19 handoff below.

## Live repository inventory

- Default branch: `main`, exact SHA above.
- Branch inventory: 33 branches including `main`.
- Open PR inventory: exactly one, #578. PRs #536 and #541 are historical only.
- Formal GitHub Releases: none returned.
- Branch listing reports `protected=false` for `main`; rulesets query returned an empty list. The branch-protection endpoint returned 403 to this integration, so the required status-check/review rules could not be independently inspected. Treat branch protection as **unconfirmed** and verify in GitHub repository settings.

## Exact-HEAD CI — PR #578 HEAD

All four applicable workflows below completed successfully on `121b10d187b80f42625cf23ac78881fb209a2d09`:

- [Python tests](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/45007660609) — 1,613 passed, 4 skipped, 96 subtests passed.
- [PAPER lifecycle and safety](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/45007660634) — 82 passed.
- [Linux Bubblewrap + packaged CPython](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/45007660575) — 69 passed. The workflow builds the protected runtime package and exercises the packaged interpreter and multiprocessing adapter probe inside Bubblewrap.
- [Windows EXE and installer](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/45007660587) — both jobs passed. The installer job completed silent v1 install, in-place v2 upgrade, launch, PAPER health check, silent uninstall, process/task cleanup and Learning Vault SHA-256 preservation.

Unexpired Windows artifacts:
- [Portable ZIP](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/45007660587/artifacts/14748651526), 65,932,024 bytes; upload archive SHA-256 `24c6cf95c5378290b24c6c4d00850b3ff4f2750b1ebbe56d04e16fec0e7023de`.
- [Installer ZIP](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/45007660587/artifacts/14748438404), 233,807,991 bytes; upload archive SHA-256 `731309b9a0efad900473c9c415ef8126e549b7cbea13135e9bbc413c2f4e891f`.

The Vercel preview is not a code test. Android was not triggered by the PR's changed paths. No Snyk result was present in the exact-HEAD check set.

## Connector runtime — implemented vs production-ready

Implemented and CI-tested:
- Explicit Linux runtime manifest with canonical path, overlap, symlink, hard-link, special-file, permission and mount-boundary validation.
- Revalidation immediately before sandbox command construction.
- Packaged CPython 3.11 runtime and explicit ELF dependency closure.
- Real Bubblewrap execution with host-file/tool/network denial.
- Existing multiprocessing `IsolatedConnectorAdapter` exercised from inside Bubblewrap, including bounded IPC, timeout and process-group cleanup.

Still blocked from production:
- The test enters Bubblewrap first and then starts the adapter. The trusted production parent/supervisor still does not construct the strict manifest-backed command and launch the worker through it.
- Runtime inventory is unsigned; hashes alone do not establish authenticity.
- The installer/runtime trust boundary and race-resistant package immutability still need implementation and adversarial verification.
- Linux network remains deny-all; provider-specific HTTPS egress is not implemented.
- Windows Job Objects limit process/resource use but do not provide filesystem/network isolation.
- Do not connect untrusted third-party adapters to `ConnectorRegistry` or enable third-party execution.

## Global readiness — current assessment

| Workstream | State | Verified evidence / next gate |
|---|---|---|
| Headless backend / Windows | Yellow | EXE smoke and installer lifecycle pass in CI; physical low-memory PC validation and operational recovery remain. |
| Adaptive runtime | Yellow | Windows resource sampling, constrained PAPER policy, worker limits and cross-process leases have CI coverage; sustained low-memory/restart validation on target PC remains. |
| PAPER / financial risk | Green in CI | 82 PAPER lifecycle/safety tests on exact PR HEAD; longer endurance and fault-injection coverage remain. Keep PAPER-only. |
| Market data / Radar | Yellow | Public read-only connectors and data-quality validation exist; end-to-end freshness/provenance/outage validation remains. |
| Connector isolation | Yellow / production blocked | Packaged CPython and Bubblewrap probes pass; production supervisor integration, authenticated package, TOCTOU, egress and Windows boundary remain. |
| Research / learning | Yellow | Research/evidence pipeline exists; verify durable persistence, OOS validity and cross-department adoption. |
| Learning Vault | Yellow | Installer upgrade/uninstall preservation passes; operational backup/restore, migrations, corruption recovery and organization isolation remain. |
| Linux application | Yellow | Linux sandbox/runtime CI passes; full backend package install/start/health/upgrade/uninstall remains. |
| Android / remote | Yellow | Android workflows exist but are not triggered by this PR; latest APK and physical device/rotation/reconnect evidence must be rechecked when mobile paths change. |
| LAN / Tailscale / discovery | Yellow | Partial architecture exists; physical reconnect, offline operation and long-running remote validation remain. |
| Virtual office | Yellow | Authenticated backend snapshot foundation exists; verify real task-state integration and device layouts. |
| Release / documentation | Yellow | No formal release; signed/reproducible platform release process remains. |

## Next engineering sequence

1. Design the trusted production supervisor/launcher contract and integrate the strict manifest-backed Bubblewrap invocation without an unsandboxed fallback.
2. Add adversarial tests for manifest tampering, package replacement/TOCTOU, process descendants, crash, cancellation and cleanup.
3. Bind runtime package authenticity and immutable installation to the actual installer lifecycle.
4. Keep Linux egress deny-all until provider-specific network policy is independently reviewed and tested.
5. Keep third-party connector execution disabled on Windows until filesystem and network isolation are implemented and tested.
6. Continue Linux application packaging, Vault backup/restore/isolation, and platform readiness after the connector security boundary.
7. Validate the first install on the user's physical PC only after CI and release artifacts are stable; identify any remaining physical-only checks explicitly.

VST remains PAPER-only. Do not access or expose credentials, connect private exchange accounts, enable LIVE, or execute financial operations. Work only in this repository; never modify `main` directly.

---

# HISTORICAL HANDOFF — 2026-11-19 (superseded by the 2026-11-22 checkpoint above)

**Repository:** `AndreVazao/VazaoSovereignTrader` only.  
**Verified main:** `f4b5811b59f71efcc4d2fcbcf3441efd05cb595e`.  
**Active development:** [PR #577](https://github.com/AndreVazao/VazaoSovereignTrader/pull/577), branch `feat/connector-worker-filesystem-egress-isolation-2026-11-17`.  
**Current branch HEAD:** includes the Linux sandbox prototype and a browser connector hard block enforcing the PAPER-only policy; exact-head CI must be checked before merge.

## Verified repository state

- Default branch is `main`; repository is public and the linked GitHub integration currently has push/admin permissions.
- Exactly one open PR was returned: #577. It remains **DRAFT**, open and unmerged. GitHub reports `mergeable=true`; that is not a security or release approval.
- The branch inventory returned 33 branches, including `main`; historical branches must be audited before deletion or reuse.
- No formal GitHub Release was returned. CI artifacts are not formal releases and do not prove installation on the user's PC.
- The branch-protection endpoint is not independently readable by this integration; do not infer protection from an empty ruleset response.

## Latest fully validated code SHA

`1cbc11396510f990bc5ed80b7f50484df734a83f` passed all four applicable PR workflows on that exact SHA:

- [Python tests #3621](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/44370289788) — success.
- [PAPER smoke #350](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/44370289899) — success.
- [Windows EXE/installer #1326](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/44370289935) — both `build-exe` and `build-installer` succeeded. The installer job built a previous-version installer and upgrade installer, then passed install, upgrade, launch, health, uninstall and Learning Vault preservation smoke tests.
- [Connector sandbox Linux #26](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/44370290273) — success; real Bubblewrap enforcement test executed.

Windows artifacts from run #44370289935:
- Portable ZIP [artifact 14459107984](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/44370289935/artifacts/14459107984), 65,942,590 bytes, SHA-256 `ad2c0528e2ccea06ab8655ad2e082e60e20fea0f5b3566fad01ba4529bfb92c8`.
- Installer [artifact 14459361478](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/44370289935/artifacts/14459361478), 233,826,112 bytes, SHA-256 `7f5fac51acc8345a615fa4a8ea2eccc05150ec5a8472b10188435a3b8b46fc91`.

The current PR branch subsequently received documentation corrections. These earlier results validate the code SHA above, not any later branch HEAD. Recheck every applicable workflow against the live HEAD.

## Connector sandbox — implementation and blockers

The current PR contains a Linux Bubblewrap command builder and a real enforcement test. It:
- creates user/PID/IPC/UTS/network namespaces and denies host network access;
- clears inherited environment variables and sets minimal PATH/HOME/TMPDIR;
- mounts selected system/runtime roots read-only;
- masks the complete host `/usr/local` subtree with private tmpfs and fails closed if the path is a symlink or non-directory;
- uses bounded private `/tmp` and `/work` tmpfs;
- rejects unsupported platforms, invalid sizes, unsafe roots and undeclared executables.

**Do not merge or enable third-party connectors yet.** Remaining blockers:
- Broad read-only `/usr` still exposes host system binaries/tools. Replace it with a reviewed minimal runtime closure and add executable-discovery/callability negative tests.
- The sandbox is not integrated into `IsolatedConnectorAdapter`, the supervisor or `ConnectorRegistry`; no production lifecycle is implemented.
- Provider HTTPS egress allowlisting is not implemented; the current Linux namespace is deny-all.
- Windows filesystem/network isolation is absent; Job Objects only enforce process/resource boundaries.
- TOCTOU, hard-link, traversal, symlink/reparse-point, child-process, crash-cleanup and policy-reload adversarial coverage remains incomplete.
- Keep all third-party connector execution disabled until every required OS boundary is positively enforced.

## Global product readiness

| Area | Verified evidence | Remaining work |
|---|---|---|
| Headless backend / Windows | EXE smoke; exact-head installer install/upgrade/launch/health/uninstall and Vault preservation passed | Physical low-memory Windows PC validation; operational recovery |
| Adaptive resources | Sampling, budgets, cross-process leases and worker OS resource limits have CI coverage | Sustained low-memory and crash/restart validation on target PC |
| PAPER / risk | PAPER smoke passed on exact SHA; PC/Android interfaces remain PAPER-only | Longer end-to-end PAPER soak and broader risk/fault-injection coverage |
| Market Data / Radar | Public read-only CCXT connectors and authenticated routes are implemented | More provider coverage; freshness, provenance and outage tests end-to-end |
| Connector isolation | Linux Bubblewrap prototype tested | Complete Linux runtime closure, Windows boundary, egress policy, lifecycle and registry integration |
| Research / strategy | Research/evidence and readiness pipeline exist; historical Strategy Advisor branch remains a candidate | Audit and recover only after connector security priority; verify OOS and persistence behavior |
| Learning Vault | Windows upgrade-preservation SHA-256 smoke passed | Operational backup/restore, migrations, corruption recovery and organization isolation |
| Linux | Linux sandbox enforcement workflow exists | Linux application packaging/install/start/health/upgrade/uninstall |
| Android | APK and emulator workflows exist; prior UI smoke evidence recorded | Re-check current path-triggered runs when mobile files change; physical device/rotation/reconnect validation |
| LAN / Tailscale | Partial architecture and connectivity code | Physical reconnect, offline and long-running remote operation |
| Virtual office | Authenticated backend snapshot integration exists | Verify backend-confirmed task state and physical PC/phone layout |
| Release | No formal release | Reproducible signed release lifecycle for declared platforms |

The current PR changes only the connector sandbox/documentation area, so Android and other unrelated path-filtered workflows are not required for this exact change. Inspect their path filters and trigger state when their files change.

## External checks and safety

- Vercel previews are informational and never count as code tests.
- Snyk is not an acceptance gate while the user's free-tier monthly quota is exhausted; do not treat its status as a vulnerability finding.
- Keep VST PAPER-only. No exchange/account linking, credentials, LIVE activation, financial operations, transfers or withdrawals.
- Never expose or copy secrets. Do not access or modify the user's physical PC without explicit authorization.
- Work only in this repository. Keep one active development branch and one advancement PR; never edit `main` directly.
- Merge only after exact-head applicable checks pass, security blockers are resolved, review/mergeability is stable and repository protections permit it. Verify post-merge main SHA and workflows.

## Browser execution safety — 2026-11-19

A source audit found that `BrowserTradingConnector` previously accepted `live_enabled: true` plus a confirmation phrase from local configuration. The class was not integrated into the live `ConnectorRegistry` or the engine's primary REAL route, but the configurable order-submit path contradicted the current PAPER-only product contract. The current branch now hard-denies every browser order request with `live=True`, regardless of local configuration, before opening the page. Regression tests cover both buy and sell methods and verify no action log is written. No live operation or external account interaction was performed.

## Next engineering sequence

1. Narrow the Linux runtime mount from broad `/usr` to a minimal reviewed closure; add host executable discovery/callability and mount-escape tests.
2. Complete adversarial Linux filesystem/process tests and bounded worker lifecycle cleanup.
3. Implement and independently test Windows filesystem/network isolation, or keep Windows third-party workers disabled.
4. Define provider-specific HTTPS egress enforcement with DNS rebinding, redirects, private-address and proxy escape tests.
5. Integrate the verified boundary into the worker supervisor and registry only after platform gates pass.
6. Recover strategy/research and SQLite persistence work in a later single-PR increment.
7. Build Linux application packaging and continue platform/Vault/release validation.

---

# CURRENT AUTHORITATIVE HANDOFF — 2026-11-17

**Repository:** \`AndreVazao/VazaoSovereignTrader\` only.  
**Verified main:** \`f4b5811b59f71efcc4d2fcbcf3441efd05cb595e\` (PR #576 squash merge, 2026-11-17 07:54:43 UTC).  
**Development policy:** one active advancement branch and one open PR; never write directly to \`main\`.

## Verified GitHub state

| PR | Scope | Result | Merge commit |
|---|---|---|---|
| [#572](https://github.com/AndreVazao/VazaoSovereignTrader/pull/572) | Public CCXT connector registry/API | Merged | \`fb59ef5fedbf3df8b9557d2570810c50340fa1a7\` |
| [#573](https://github.com/AndreVazao/VazaoSovereignTrader/pull/573) | One-shot spawned connector worker foundation | Merged | \`ed7a4494863fc680f385967a9e99e9df9c17ac67\` |
| [#574](https://github.com/AndreVazao/VazaoSovereignTrader/pull/574) | Remove REAL activation controls from PC/Android interfaces; mobile mode PAPER-only | Merged | \`9b3afee4b753eed7518e0cb5811f4cca5101f96d\` |
| [#575](https://github.com/AndreVazao/VazaoSovereignTrader/pull/575) | Cross-process adaptive leases for backtest/simulation/analysis | Merged | \`d2f0d2f43259b62c96932b8c48dab879dd77cd65\` |
| [#576](https://github.com/AndreVazao/VazaoSovereignTrader/pull/576) | OS resource limits and process-tree cleanup for connector workers | Merged | \`f4b5811b59f71efcc4d2fcbcf3441efd05cb595e\` |
| [#577](https://github.com/AndreVazao/VazaoSovereignTrader/pull/577) | Linux Bubblewrap connector sandbox prototype | Open, draft; not merge-ready | Pending |

The open-PR inventory contains only #577. The repository has 33 branches: \`main\`, the active PR branch and 31 other branches without an open PR. Do not delete or merge those other branches until their file-level work is classified.

The tag inventory contains \`mobile-v0.4.1\`; the releases endpoint returned no formal GitHub Releases. CI artifacts are not formal releases.

GitHub currently reports \`main\` as \`protected=false\`. This is a process risk: direct writes are technically possible even though this project requires PR-only changes. The available GitHub integration can inspect protection but cannot change branch-protection settings; an owner must configure a ruleset requiring PRs and blocking force-push/deletion. Do not bypass this requirement.

## Active development — PR #577

Branch: \`feat/connector-worker-filesystem-egress-isolation-2026-11-17\`.  
Base: \`main\` at \`f4b5811b59f71efcc4d2fcbcf3441efd05cb595e\`.  
PR: open and draft. Keep it draft; do not merge until the broader security acceptance gates pass.

Always obtain the current HEAD from GitHub before reading check results. This handoff deliberately does not hardcode the current PR HEAD or run IDs because both change during development. Exact-head Python, PAPER, Linux and Windows results must be read from the PR's current check runs. A successful Vercel preview is informational and never counts as a code test.

### Current sandbox scope

The PR adds \`PC_ENGINE/core/connector_worker_sandbox.py\`, a Linux Bubblewrap command builder, a dedicated \`Connector sandbox Linux\` workflow, focused tests and the implementation plan.

The prototype currently:
- Creates user, PID, IPC, UTS and network namespaces; network access is denied entirely.
- Clears inherited environment variables and sets only a minimal PATH, HOME and TMPDIR.
- Mounts selected runtime roots read-only and uses private, size-bounded \`/tmp\` and \`/work\` tmpfs mounts.
- Canonicalizes executable/runtime paths and fails closed for unsupported platforms, missing Bubblewrap, sensitive runtime roots and invalid limits.
- Has real Linux enforcement tests for host-file denial, loopback-network denial, inherited-environment removal, normalized HOME/TMPDIR, both tmpfs capacities, and symlinked/broad path rejection.

A test-harness mismatch on an earlier HEAD caused one Linux assertion to fail even though the sandbox returned the expected output; the assertion was corrected and the current HEAD must be rechecked. Do not describe the command builder as a complete sandbox.

### Security limitations — merge blockers

- The command builder is not integrated with \`IsolatedConnectorAdapter\` or \`ConnectorRegistry\`.
- Provider-specific HTTPS egress allowlisting is not implemented; the prototype denies all network access.
- Windows filesystem/network isolation is not implemented. Windows Job Objects provide resource/process-tree controls, not a filesystem/network sandbox.
- Adversarial traversal, symlink/TOCTOU, hard-link, child-process, crash/cleanup and policy-reload coverage remains incomplete.
- Keep connector workers disconnected from \`ConnectorRegistry\`; do not load untrusted third-party adapters.
- The sandbox must remain fail-closed if any platform control cannot be positively verified.

Snyk reports free-tier quota exhaustion, not a vulnerability finding. The user's explicit instruction is to ignore Snyk until December 2026; it is not a November code-test acceptance gate. Reassess in December. Real code/test/security failures remain blocking.

## Implemented runtime on main

### Trading safety and connectors
- VST remains PAPER-only. No LIVE activation, order placement, transfers, withdrawals, exchange credentials or financial account linking.
- PR #574 removed REAL activation controls from PC and Android interfaces; mobile mode selection is restricted to PAPER.
- PR #572 added authenticated read-only connector routes: \`GET /connectors\` and \`POST /connectors/{provider_id}/read\`.
- The first adapter uses public CCXT ticker, OHLCV and order-book reads. It reuses existing MarketRadar clients and locks; it does not create duplicate exchange sessions.
- U-Hodler, private account reads, Android UI automation and Android virtualization are not integrated.

### Adaptive resources and worker lifecycle
- PR #575 adds OS-backed cross-process leases for optional backtest, simulation and analysis work.
- PR #576 adds POSIX \`RLIMIT_AS\`/\`RLIMIT_CPU\` while preserving inherited ceilings, Windows Job Object memory/CPU-time limits, process-tree cleanup and credential-shaped environment filtering.
- These controls apply only to VST code paths using them. They are not a general-purpose sandbox and do not isolate filesystem or network access.

### PAPER collector and low-memory PC
- The mainline collector uses bounded public CCXT request timeouts, cooperative stop checks between venue/symbol requests, bounded shutdown waiting and diagnostics that retain a live worker reference after timeout.
- Compact resource policy slows optional polling and defers heavier learning work without disabling core public market data or PAPER bookkeeping.
- [Issue #560](https://github.com/AndreVazao/VazaoSovereignTrader/issues/560) remains open for physical Windows 10 validation at approximately 3 GB RAM. CI tests do not replace that target-PC test.

## Workflows defined on main

- Python tests
- Trading engine PAPER smoke
- Windows EXE and installer
- Android APK
- Android emulator/Maestro UI smoke
- Obscura cloud smoke
- Shared learning service
- Diorama office prototype
- Artifact pruning

PR #577 adds a dedicated Linux Bubblewrap enforcement workflow on its branch. There is still no Linux application packaging/install lifecycle workflow. Determine applicability from each workflow's event and path filters; a skipped workflow is not a failure.

## Product readiness matrix

| Area | State | Evidence / remaining work |
|---|---|---|
| Headless backend / Windows | Yellow | EXE and full installer lifecycle have passed CI on earlier exact heads; current PR Windows installer must finish; physical low-memory PC test remains |
| Adaptive resources | Yellow | Resource sampling, cross-process leases, POSIX limits and Windows Job Objects tested; sustained constrained-hardware validation remains |
| PAPER and risk | Yellow | PAPER smoke and safety-boundary tests pass; sustained end-to-end PAPER evidence and broader recovery validation remain |
| Market Data / Radar | Yellow | Public CCXT read-only path exists; more providers and end-to-end freshness/provenance evidence remain |
| Third-party connectors | Yellow | Worker has resource/process limits; Linux sandbox is a prototype and registry remains disconnected; Windows filesystem/network boundary and provider egress policy absent |
| Research / Strategy Advisor | Yellow | PAPER study exists; Strategy Advisor/discovery branch has unique work requiring audit and integration |
| Learning Vault | Yellow | Installer upgrade/uninstall preservation by SHA-256 tested; operational backup/restore, migration and organization-isolation proof remain |
| Linux application | Red | No application package/install/upgrade/uninstall lifecycle workflow |
| Android/APK | Yellow | APK and emulator UI workflows passed on PR #574 exact head; physical-device and remote reconnect validation remain |
| LAN/Tailscale | Yellow | Architecture and partial implementation; physical reconnect and continuous remote-operation validation remain |
| Virtual office | Yellow | Authenticated backend snapshot integration exists; physical PC/phone validation and backend-confirmed task status remain |
| Releases | Red | One mobile tag; no formal GitHub Release or reproducible PC/Linux release lifecycle |

## Branch recovery queue

File-level comparison against current \`main\` identified potentially useful unmerged work:
- \`fix/paper-collector-bounded-shutdown-2026-11-11\`: its timeout/cooperative-stop changes are already present in main; branch is stale and should not be merged wholesale.
- \`feat/paper-strategy-advisor-2026-11-11\`: contains unique PAPER-only strategy discovery/advisor code and purged chronological OOS logic; audit tests and reapply on current main after PR #577.
- \`feat/exchange-readonly-mobile-office-foundation-2026-11-11\`: contains credential-vault and mobile/office changes; audit security and overlap before considering any integration. Do not link accounts or load credentials.
- \`feat/universal-platform-android-virtualization-2026-11-12\`: architecture/roadmap work only; no provider is provisioned.
- Other branches remain unclassified. Do not delete or merge by commit-count comparison alone.

## Physical validation and safety

Before any physical-PC intervention:
1. Perform a read-only inventory.
2. Create and verify SHA-256 backups of checkout, configuration, Learning Vault, artifacts and untracked files.
3. Do not terminate processes, overwrite data or change the PC without explicit user authorization.

CI evidence never substitutes for physical validation.

## Next engineering sequence

1. Finish all applicable exact-HEAD workflows on PR #577; inspect the Linux enforcement log and Windows installer lifecycle.
2. Keep PR #577 draft and unmerged while filesystem/network/lifecycle and Windows isolation gates remain incomplete.
3. Add Linux adversarial path/child-process/cleanup coverage and a reviewed provider egress design.
4. Keep untrusted connector workers disabled on Windows until an OS-enforced filesystem/network boundary exists.
5. Audit and reapply useful Strategy Advisor work on current main as the next advancement PR.
6. Continue market-data freshness, collector shutdown and PAPER → Vault end-to-end evidence.
7. Build Linux application packaging and release lifecycle.
8. Continue Android virtualization, LAN/Tailscale and virtual-office validation without linking accounts or credentials.

## Process and safety rules

- Work only in \`AndreVazao/VazaoSovereignTrader\`; DGM-MAT and Office Kit are separate projects.
- One active development branch and one advancement PR at a time. Never edit \`main\` directly.
- Verify exact PR HEAD and all applicable workflows before merge. Use squash merge with an expected HEAD SHA.
- Snyk quota exhaustion is excluded from acceptance until December 2026 by the user's instruction; do not confuse it with code/test failures.
- No physical PC access, private credentials, exchange account linking, LIVE mode or financial operations.
- Do not claim a feature, platform or physical device is validated without direct evidence.

---

# HISTORICAL HANDOFF — 2026-11-09

Este bloco é histórico. Os estados, branches, PRs e SHAs abaixo podem estar ultrapassados; consultar sempre o GitHub e o handoff atual no início do trabalho.

- Repositório exclusivo: `AndreVazao/VazaoSovereignTrader`.
- `main` após a integração da PR #552: `85487dbfd71052208e56467c2b1edec71c808457`.
- PR #552 integrada: [fix(runtime): settle engine shutdown and bound Market Data collector runs](https://github.com/AndreVazao/VazaoSovereignTrader/pull/552). HEAD testado: `71b7515e32670c7954852039d4dc920eca47b7c1`; merge commit: `85487dbfd71052208e56467c2b1edec71c808457`.
- No HEAD exato da PR #552 passaram Python tests, PAPER smoke e Windows EXE/installer. O workflow Windows confirmou instalação silenciosa v1, atualização silenciosa v2, arranque manual do EXE, HTTP health check, desinstalação silenciosa e preservação SHA-256 do Learning Vault.
- Artefactos CI da execução Windows: instalador ID `13667095348` (~222 MB) e ZIP portátil ID `13665972866` (~62 MB), run [42601453178](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/42601453178). São artefactos de CI, não uma release formal nem prova de instalação no PC do utilizador.
- PR #553 está ativa para corrigir documentação de instalação e segurança PAPER; verificar sempre o HEAD e os checks atuais: https://github.com/AndreVazao/VazaoSovereignTrader/pull/553.
- O instalador empacotado é manual-first: não arranca engine/collector, não cria tarefas agendadas e não ativa autostart. O autostart por script é um opt-in separado para source checkout, apenas depois de validação física e decisão explícita.
- A fase atual é PAPER-only e usa dados públicos/read-only. Não configurar API keys privadas de exchange, não ativar LIVE/REAL e não executar operações financeiras.
- `VST_LOCAL_TOKEN` é o token da API local, distinto de credenciais de exchange. Os scripts de setup devem configurar apenas este token.
- Não existe release formal publicada no inventário consultado. A instalação física no PC do utilizador continua a exigir validação local; CI não a substitui.
- Lacunas globais conhecidas: instalador Linux não validado; Android/APK e Tailscale não certificados fisicamente de ponta a ponta; integração end-to-end prolongada de Market Data → Radar → análise → risco → PAPER → Vault ainda requer evidência operacional.
- Segurança: sem credenciais, sem ordens, sem transferências/levantamentos, sem LIVE, sem alteração de permissões financeiras e sem acesso público à API.
- Processo: uma branch/PR de avanço de cada vez; nunca editar `main` diretamente; validar os workflows aplicáveis no SHA exato; não fazer merge com testes aplicáveis pendentes ou falhados.

---

# HISTORICAL HANDOFFS — retained for context only

# CURRENT AUTHORITATIVE HANDOFF — 2026-10-29 (Android office smoke / PR #520)

- Product repo: `AndreVazao/VazaoSovereignTrader`.
- Active PR: [#520](https://github.com/AndreVazao/VazaoSovereignTrader/pull/520), branch `feat/virtual-office-runtime-ux-2026-10-29`; **OPEN, NOT MERGED**.
- Latest observed head at this handoff: `fee0ad70ff5ab932606333175986d015504520c0`. Re-check live head and checks before acting.
- Scope: improve Android hosted-emulator evidence for the offline virtual office; the office remains a local UI demo and is not connected to the trading runtime/backend.
- Latest fix: commit `fee0ad70ff5ab932606333175986d015504520c0` changed `MOBILE_APP/test_startup_contract.py` to expect `orientation = portrait`, matching the supported Buildozer config. Previous commit `0e5bcd64a054a6ee97e49c1e4634f78ef953ef19` had reverted unsupported `orientation = all` after it caused the Android APK build to fail.
- CI snapshot on exact head `fee0ad70ff5ab932606333175986d015504520c0`: Python tests run #3260 (ID `40961763197`) SUCCESS; Android APK run #105 (ID `40961763157`) IN_PROGRESS; Android Emulator UI Smoke run #62 (ID `40961763144`) IN_PROGRESS; Windows EXE run #961 (ID `40961763250`) IN_PROGRESS. These states are a snapshot, not a final result; recheck.
- Previous runs on prior head failed for one known reason: stale test assertion `orientation = all` while spec had `portrait`. The Android APK and emulator jobs stopped during their Python precheck and produced no artifacts. The assertion is fixed on current head; the fresh runs must still be inspected.
- Emulator smoke script aims to launch the app, choose `USAR ESCRITÓRIO VIRTUAL`, assert `MARKET RADAR`, and capture `vst-chooser.png`, `vst-portrait.png`, `vst-landscape.png`, `vst-tablet-landscape.png`, validating actual PNG dimensions. The test currently changes emulator dimensions, but the app is portrait-locked; **landscape layout/rotation is NOT proven fixed** merely because the captured PNG has landscape dimensions.
- Next steps, in order: (1) re-check all four workflow results for exact head; (2) inspect Android APK job logs and download APK artifact if successful; (3) inspect emulator smoke logs/jobs/artifacts and actual PNGs, especially whether the office page opened and content is correctly laid out; (4) fix any Maestro label/accessibility, capture or dimension-check failures; (5) if portrait lock prevents landscape rendering, investigate a Buildozer-supported rotation approach rather than restoring `orientation = all`; (6) keep the PR open and unmerged until evidence is reviewed.
- Do not present old screenshots or artifacts from earlier runs as current evidence. Do not claim physical-phone, ADB, local-PC or Tailscale tests: user is away from the PC and these tests have not been performed in this checkpoint.
- Safety/architecture boundaries: PAPER/read-only; no real orders, transfers or withdrawals; no public ports/firewall changes; do not bypass authentication/MFA/Tailscale prompts. Keep the brain/runtime independent of office rendering; the virtual office is optional and currently offline demo only.
- Git workflow: small verifiable increments, one active branch/PR for this work, verify exact SHA/checks, do not merge without explicit direction and evidence.

---

# CURRENT AUTHORITATIVE HANDOFF — 2026-10-27 (PR #504 provenance gate)

- Live branch: `work/cross-org-learning-provenance-2026-10-27`; PR #504 remains OPEN and unmerged: https://github.com/AndreVazao/VazaoSovereignTrader/pull/504.
- Current head at this checkpoint: `482e7107a532ad2c4b976eda3a82c635ed2ed427`. GitHub Actions run #82 / ID `40580258249` completed SUCCESS on that exact SHA: npm install, npm tests, TypeScript check and production build all passed. See https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/40580258249.
- Snyk/Vercel combined status endpoint did not yet return completed status entries for this SHA; verify PR checks live before any merge decision. PR reports mergeable=true, which is not equivalent to release readiness.
- Latest docs-only change lists migration `202610270001_organization_scoped_provenance.sql` and explicitly warns that it is not validated against a disposable Supabase database.
- Current scope: strict provenance envelope; registry-backed organization/member/installation/agent/department checks; public-key fingerprint check; immutable enrolled signing key; server-side signature/digest verification; service-role-only atomic publication RPC; verified provenance read endpoint; CI workflow. No cloud migration was applied, no deployment or real account provisioning occurred, and no financial execution occurred.
- **Do not merge yet.** Remaining gates: (1) verify final Snyk/Vercel/required PR checks; (2) disposable Supabase migration/RPC/trigger integration tests; (3) trusted enrollment and approval flow; (4) Python adapter signing and verified-endpoint consumption; (5) shared cross-language canonicalization/golden vectors before signing from Python; (6) resolve and verify source-artifact lineage before treating lineage claims as trusted. Keep shared learning advisory only, PAPER/read-only, no orders/transfers/withdrawals.
- Immediate next action: add a disposable-database migration test harness or, if no safe test database is available, add a local PostgreSQL/Supabase-compatible integration test workflow without touching production. Then implement lineage verification as a separate, tested increment.

---

# CURRENT AUTHORITATIVE HANDOFF — 2026-10-04 (private endpoint lease API merged; client contract documented)

- PR #331 [private Tailscale address validation](https://github.com/AndreVazao/VazaoSovereignTrader/pull/331) merged at `44da885c3a839fae5669caa39dba4f35dfb80788`.
- PR #332 [owner-scoped expiring endpoint leases](https://github.com/AndreVazao/VazaoSovereignTrader/pull/332) merged by squash at `c5db8a024d22f5206b62778c1b214c9c40359fc1`. Exact PR head `71ba1a1c6ecdb8d0bfaa3bc9ae2d99c93f7d9dc7`.
- PR #333 [authoritative handoff refresh](https://github.com/AndreVazao/VazaoSovereignTrader/pull/333) merged at `4386ee4a3ffe494722aff0d0b07e700f12e21159`. Exact-head Python tests and Windows EXE workflow completed successfully.
- PR #334 [private endpoint client integration contract](https://github.com/AndreVazao/VazaoSovereignTrader/pull/334) merged at `157f27472a139a79f0421199eb91df4852335812`. Exact-head Python tests and Windows EXE workflow completed successfully.
- PR #332's exact-head checks passed: Python tests, Shared Learning validation, Windows EXE build/smoke test, Windows installer build/smoke test. Post-merge checks should still be independently verified before claiming every workflow on main is green.
- Endpoint API: `POST /api/v1/devices/endpoint` supports publish and peer lookup. Leases last five minutes, are owner-scoped, require an approved registered cloud device and signed request, enforce timestamp freshness, unique nonce replay rejection, rate limits, no-store responses and strict Tailscale address parsing.
- Migrations added by PR #332: `202610030001_private_endpoint_leases.sql` and `202610030002_endpoint_proof_nonces.sql`. Source files only; not applied to production. Nonce purge function exists but no scheduler is configured.
- Client integration contract: `docs/PRIVATE_ENDPOINT_CLIENT_INTEGRATION.md`. Existing local PC/Android pairing credentials are a separate identity system from Supabase Auth and cloud `authorized_devices`; never reuse local tokens as cloud bearer tokens or assume the local device ID equals the cloud device UUID.
- The cloud endpoint needs a deliberate cloud account session, per-install keypair, cloud enrollment/challenge/proof/approval, canonical request signing, Tailscale-only address publication, lease refresh/revoke lifecycle, and independent peer authentication. Private keys must remain protected by platform facilities and never be logged or uploaded.
- Signature proves possession of the registered key for the signed request; it does NOT prove an announced address is reachable or physically belongs to the device. A lease is routing metadata, not a transport credential.
- Next engineering gates: (1) verify post-merge CI on current main, (2) inspect exact enrollment/verification routes and existing test harness, (3) implement client key storage/signing with platform-appropriate APIs, (4) add cross-owner, pending/revoked-device, expiry, nonce replay/concurrency and outage tests, (5) confirm approved Supabase migration process, and (6) run real Windows/Android pairing/reconnect tests before claiming readiness.
- No production deployment, cloud provisioning, migration application, physical-device test or real trading was performed. No public-IP fallback; PC API remains private; cloud never executes orders or changes local risk/PAPER/REAL state. Keep PAPER/read-only defaults and all risk/preflight/REAL gates intact.
- Current main handoff base when prepared: `157f27472a139a79f0421199eb91df4852335812`. Verify live main SHA before future work.

---


---

# VAZAO SOVEREIGN TRADER — PROJECT CONTEXT & CONTINUATION PLAN

> **Current handoff:** See the authoritative status section immediately below. Historical handover sections later in this file are retained for context and may be stale.

## CURRENT AUTHORITATIVE HANDOFF — 2026-10-02 (verified live after PR #317)

**Treat this section as the current status.** Older sections below are historical handovers and may contain stale branch/SHA references; verify live GitHub before acting.

- Current main SHA at this handoff's base: `fa28b736a5f7eb09fffea8935065f23edbd7e1d2`.
- PR #316 merged: master roadmap and agreements documentation, resulting SHA `43eba2a94dd490e89b997300a422a8b7e62c15b0`.
- PR #317 merged: [evidence-backed opportunity registry](https://github.com/AndreVazao/VazaoSovereignTrader/pull/317), resulting main SHA `bd7cb11c68b312b46995edef16106b207854513f`.
- Post-merge Python tests run [37016998573](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/37016998573): SUCCESS on exact main SHA `bd7cb11c68b312b46995edef16106b207854513f`.
- Post-merge Windows EXE run [37016998510](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/37016998510): SUCCESS on exact main SHA `bd7cb11c68b312b46995edef16106b207854513f`.
- PR #319 merged the refreshed authoritative handoff; merge SHA `fb403faf0c9619e039d96e76e899b5c9a9bb2836`. Exact-head Python run 37044954997: SUCCESS on `0cfc3dd5529bf1a307a8eba95f6a0a9224d10f7d`. Post-merge Python run 37045128219 and Windows EXE run 37045128363: SUCCESS on `fb403faf0c9619e039d96e76e899b5c9a9bb2836`.
- PR #321 merged the official-source policy boundary; resulting main SHA `fa28b736a5f7eb09fffea8935065f23edbd7e1d2`. Exact-head Python run 37045834390 and Windows EXE run 37045834261: SUCCESS on `876cad36ca23033c6fa271632f267176e7091d7d`. Post-merge Python run 37046255335: SUCCESS on `fa28b736a5f7eb09fffea8935065f23edbd7e1d2`. Post-merge Windows run 37046255808: build-exe job SUCCESS; installer job was still IN_PROGRESS at this handoff snapshot, so recheck the run before claiming the entire workflow succeeded.

### Opportunity registry now on main
- `PC_ENGINE/opportunity/registry.py`: typed categories/statuses, HTTPS provenance validation, discovery/source timestamps, expiry checks, finite estimate/cost validation, explicit transition allowlist, append-only JSONL persistence and idempotent identical writes.
- New records must begin at `DISCOVERED`; direct status bypass is rejected. Records must remain `paper_only=true` and `execution_authorized=false`.
- `tests/test_opportunity_registry.py` covers provenance, timestamps, eligibility evidence, positive estimate, transitions, expiry, PAPER invariants, persistence, malformed rows and initial-state bypass.
- `docs/OPPORTUNITY_REGISTRY.md` defines schema, states, persistence and limitations.
- Scope intentionally does **not** include network fetching/caching, account probing, dashboard integration, orders, transfers, bot activation, copy-trading subscriptions or reward claims.

### Official source policy boundary merged (PR #321)
- `PC_ENGINE/opportunity/source_policy.py`: exact-host HTTPS allowlist, normalized source URLs, strict hostname/port/credential checks, observation/capture timestamp validation, SHA-256 digest validation, cross-origin redirect rejection and deterministic evidence fingerprints.
- `tests/test_opportunity_source_policy.py`: 10 deterministic tests for allowlist, deceptive hostnames, redirect origin, timestamps, digest and fingerprint behavior.
- `docs/OPPORTUNITY_SOURCE_POLICY.md`: scope and future fetcher requirements.
- This module does not make HTTP requests or store page content. It validates caller-supplied metadata only.

### Next engineering step
Implement a separately reviewed, read-only public-source fetch/cache adapter that uses `OfficialSourcePolicy` but remains disabled unless explicitly invoked. Add strict connect/read timeouts, response-size and content-type limits, bounded redirects with origin revalidation, rate limiting, source hashing, cache freshness/expiry, malformed/unavailable-source states and deterministic tests. Treat fetched text as untrusted data. Do not add account login, credentials, broad crawling, claim actions, trading, transfers or dashboard integration in this increment.

### Official-source policy boundary — current implementation branch
- Branch: `feat/official-source-policy-boundary`, based on main `fb403faf0c9619e039d96e76e899b5c9a9bb2836`.
- Added `PC_ENGINE/opportunity/source_policy.py`: explicit exact-host HTTPS allowlist, canonical URL validation, deceptive-host rejection, timestamp/digest validation, cross-origin redirect rejection and deterministic evidence fingerprints.
- Added `tests/test_opportunity_source_policy.py` and `docs/OPPORTUNITY_SOURCE_POLICY.md`.
- Updated this roadmap's Track C to distinguish the completed validation boundary from the still-unimplemented network fetch/cache adapter.
- This increment makes no network calls and does not store page content. Tests/CI are pending until the PR head is finalized.

### Unchanged operating constraints
PAPER by default; no automatic REAL activation; preserve Readiness, preflight, Risk Engine, RealModeGuard, reconciliation and explicit operator approval. No cloud resources, paid services, deployments, account provisioning or spending without explicit authorization. MFA/CAPTCHA/anti-bot/security challenges remain human-handled. Never commit/log secrets. Always inspect exact PR head, diff and required CI before merge, then verify post-merge workflows and refresh this handoff through a PR.

### Copy/paste continuation prompt
Continue `AndreVazao/VazaoSovereignTrader` in Portuguese (Portugal), warm/direct tone. First read the CURRENT AUTHORITATIVE HANDOFF at the top of `docs/PROJECT_CONTEXT.md`, then read `docs/MASTER_ROADMAP_AND_AGREEMENTS.md`, `docs/OPPORTUNITY_DISCOVERY_AND_CAPITAL_LADDER.md`, and `docs/OPPORTUNITY_REGISTRY.md` from live main. Verify main SHA, open PRs and CI live; do not trust historical handovers below. PR #317 merged at `bd7cb11c68b312b46995edef16106b207854513f`; post-merge Python run 37016998573 and Windows EXE run 37016998510 succeeded. PR #319 merged the refreshed handoff at `fb403faf0c9619e039d96e76e899b5c9a9bb2836`; its post-merge Python and Windows workflows succeeded. PR #321 merged the metadata-only official source policy at `fa28b736a5f7eb09fffea8935065f23edbd7e1d2`; exact-head Python run 37045834390 and Windows run 37045834261 succeeded. Post-merge Python run 37046255335 succeeded; post-merge Windows run 37046255808 had its EXE job successful while the installer job was still in progress at this snapshot. Next: implement a bounded read-only fetch/cache adapter with timeout, response size/type, redirect, rate-limit, hashing and expiry controls. Keep account access and execution out of scope. Keep PAPER-only, no execution side effects, no secrets, no cloud/spend, no bypass of existing REAL safety gates. Merge only when exact-head required CI is green and review has no blocker; verify post-merge workflows and update context in another PR.


Last updated: 2026-10-02 (UTC) — PR #316 merged as 43eba2a94dd490e89b997300a422a8b7e62c15b0; PR #317 open on feat/opportunity-registry-schema; exact-head CI pending after latest safety test
Repository: https://github.com/AndreVazao/VazaoSovereignTrader
Project: Pessoal programação
Owner's language/tone: Portuguese (Portugal), direct, collaborative; user often says “irmão”.
Purpose: durable handover for new ChatGPT conversations.

## 0. Mandatory rules

1. Read this file and verify live GitHub state before acting.
2. Continue the roadmap autonomously on safe repository/code work.
3. Always use a dedicated branch and PR; never push directly to main for normal feature work.
4. Merge autonomously when exact-head required CI is green, the PR is mergeable and review finds no blocking defect.
5. Never create Supabase/Vercel/cloud resources, deploy, incur costs, or provision real accounts without current cost/terms review and André's explicit authorization.
6. Never expose or commit passwords, tokens, keys, recovery codes, balances, private trade histories or exchange credentials.
7. Fail closed. Never bypass readiness, preflight/reconciliation, Risk Engine, RealModeGuard or PAPER/REAL gates.
8. Keep only one active implementation PR wherever practical.
9. Before finishing a session, update this context with completed work, exact branch/PR/SHA, CI outcomes, blockers and next action.

## 1. Core objective

Get VazaoSovereignTrader to a genuinely installable Windows PC state where it can run PAPER continuously, collect public market data, build its own evidence and studies, survive restarts, and only later consider REAL after all readiness and risk gates are satisfied.

Immediate operational goal: data accumulation and research, not live trading.

## 2. Current main state

PR #223 (device proof, admin approval and rate-limit hardening) was merged by André.
Current main SHA after PR #263: 648502928c0426bd86334c7f3d4957d42f4162a7.

Previous main validation before PR #263:
- Windows EXE run 36672120924: SUCCESS.
- Shared Learning Service run 36672120901: SUCCESS.
- No open PRs and no open issues at the time of this context update.
- Old branches were deleted manually by André.

PR #223 and predecessor consolidation work are complete. Do not reopen them.

## 3. Active implementation — Windows runtime + operational diagnostics

Branch: feat/paper-study-harness
Active PR will cover the reusable PAPER study harness.

Implemented:
- setup_windows.ps1 installs Python runtime, PC requirements, Playwright Chromium and persistent data directories.
- install_windows_autostart.ps1 installs two Windows Scheduled Tasks:
  - VazaoSovereignTrader for the PAPER-first engine.
  - VazaoSovereignTrader-MarketData for independent public WebSocket collection.
- Both tasks restart after failures and start at Windows boot.
- The WebSocket collector receives explicit config/data paths and resolves relative paths from repository root, preventing working-directory bugs.
- verify_pc_install.ps1 checks compilation, required imports, Playwright availability, PAPER/observational safety defaults and the full Python test suite.
- Installation/data-collection documentation was updated.
- No exchange API key is required for initial public-data collection.
- No cloud resources, deployment, account provisioning or paid service was created.

Architecture:
- The main PAPER engine already contains PaperMarketCollector for OHLCV/state/confluence/outcome evidence.
- The separate WebSocket collector adds normalized public trade tape, cross-venue lead/lag candidates and latency observations from Binance, Coinbase and OKX.
- The collectors are intentionally independent so market-data accumulation can continue if the trading engine stops.
- Neither collector submits orders or activates REAL.

## 4. Data pipeline target

public market feeds
-> normalized local tape
-> market state
-> strategies
-> confluence/evidence
-> PAPER outcomes
-> OOS/walk-forward/cost validation
-> readiness history/trend/scorecard
-> only if all gates pass, guarded REAL review

Key local artifacts:
- PC_ENGINE/data/radar/websocket_events.jsonl
- PC_ENGINE/data/radar/websocket_lead_lag.jsonl
- PC_ENGINE/data/radar/websocket_latency_edges.jsonl
- PC_ENGINE/data/radar/lead_lag_learning.json
- PC_ENGINE/data/radar/state_signature_learning.jsonl
- PC_ENGINE/data/radar/state_outcomes.jsonl
- PC_ENGINE/data/radar/evidence_ledger.jsonl
- PC_ENGINE/data/radar/readiness_history.jsonl

## 5. Existing safety architecture

Already merged:
- PAPER-first startup.
- Risk Engine.
- RealModeGuard.
- Readiness pipeline.
- Market freshness/data-quality gates.
- PAPER evidence ledger and learning.
- Champion/Challenger.
- OOS/walk-forward/regime validation.
- Financial and order reconciliation.
- Recovery state.
- Sovereign Market Radar.
- Capital Opportunity Engine.
- WebSocket lead/lag and latency evidence.
- Shared-learning service scaffold with cloud sync disabled by default.
- Device proof, admin approval and database-backed rate limits.

No verified REAL promotion has occurred. Preserve this state unless explicitly verified otherwise.

## 6. Cloud/security blockers

Still NOT AUTHORIZED:
- Supabase project creation.
- Vercel shared-learning deployment.
- Real account provisioning.
- Paid data-provider activation.

Before cloud activation:
- review current official costs/limits/terms;
- obtain explicit authorization;
- deploy only after integration/security tests;
- verify RLS, service-role grants, tenant isolation, expiry/replay/concurrency and audit behavior;
- add MFA/step-up for admin actions;
- add edge/WAF rate limiting and abuse monitoring;
- complete vault recovery, signed/versioned configuration and safe account recovery.

Cloud learning remains advisory and must never authorize REAL.

## 7. Completed since previous handover

- PR #225 merged: market-data heartbeat, exchange metrics, reconnect/error counters and authenticated `/market-data-health`.
- PR #226 merged: authenticated `/diagnostics`, latest event by venue/symbol, local storage growth metrics, deterministic JSON export and cockpit diagnostics panel.
- Exact-head CI for PR #226: Python tests SUCCESS (run 36673761535); Windows EXE SUCCESS (run 36673761420).

## 8. Active implementation — PAPER study harness

Branch: feat/paper-study-harness

Implemented:
- reusable PAPER study engine over local `market_states.jsonl`;
- net outcomes after configured costs;
- chronological OOS train/test;
- walk-forward folds;
- regime breakdown;
- deterministic Monte Carlo bootstrap;
- configurable signal vs high-confidence/high-confluence policy comparison;
- local study runner producing `paper_study_report.json`;
- unit tests and installation documentation.

Safety: research/PAPER only. No order submission, risk mutation, cloud activation or REAL promotion.

## 9. Completed research/runtime hardening

- PR #227 merged: reusable PAPER study harness with chronological OOS, walk-forward, regime analysis and Monte Carlo.
- PR #228 merged: WebSocket timestamp/latency validation gate.
- PR #229 merged: continuous PAPER studies from the market-data collector.
- PR #230 merged: fresh WebSocket timing validation required for REAL readiness; fail-closed.

## 10. Active implementation — cockpit research status

Branch: feat/cockpit-research-status

Implemented:
- authenticated `/research/status` endpoint;
- exposes PAPER study and WebSocket timing report state, age and payload;
- explicit PAPER-only/read-only semantics;
- tests and installation documentation.

## 11. Active implementation — Windows installation health report

Branch: feat/windows-installation-health-report

Implemented:
- verify_pc_install.ps1 now writes PC_ENGINE/data/logs/installation_health.json after all required verification steps pass;
- report includes runtime/config/dependency/Playwright/test status, scheduled-task state and token-presence boolean;
- report contains no secret material;
- documentation updated.

This improves deterministic post-install verification without creating cloud resources or changing execution mode.

## 11. Next actions

1. Finish/review branch feat/windows-runtime-bootstrap.
2. Open one PR for it.
3. Wait for exact-head CI: Python tests, Shared Learning Service where applicable, Windows EXE.
4. Inspect final diff and merge automatically if green and no blocking defect.
5. Verify main and CI after merge.
6. Next branch: operational self-diagnostics:
   - startup/collector health state;
   - last received market event per venue/symbol;
   - data age and feed reconnect counters;
   - local disk/data-growth monitoring;
   - authenticated cockpit status for engine + market-data collector;
   - deterministic diagnostics export.
7. Then expand the study pipeline: common PAPER harness, strategy comparison, OOS/walk-forward, Monte Carlo and regime analysis.
8. Then validate WebSocket timestamps/latency rigorously before treating lead/lag as economically meaningful.

## 12. Active implementation — REAL readiness timing gate

Branch: feat/readiness-timing-gate

Implemented:
- REAL readiness requires a fresh WebSocket timing validation report by default;
- missing, stale or failed timing validation adds `websocket_timing_validation_required` to blockers;
- timing status is exposed in readiness output;
- configuration and documentation updated.

This is an additional fail-closed gate. It does not activate REAL or bypass any existing control.

## 13. Installation target

1. Install/prepare runtime.
2. Configure local API token.
3. Run verification.
4. Install automatic startup.
5. Reboot or start the two tasks.
6. Open local dashboard/cockpit.
7. Confirm PAPER engine and market-data collector are alive.
8. Leave the PC running continuously while evidence accumulates.

No live trading account is required for this first stage.

## 14. Continuity prompt

Continue working on AndreVazao/VazaoSovereignTrader. Read this file, verify live GitHub state, then continue the active branch/PR. Work autonomously on safe code. Keep exactly one active implementation PR where practical. Merge automatically when exact-head CI is green and review finds no blocker. Do not create cloud resources or incur costs without explicit authorization. The immediate objective is a reliable installable PAPER/data-collection node that can accumulate evidence for the trader's studies while all REAL gates remain fail-closed.


## 15. Current handoff — 2026-09-30 (verified against GitHub)

### Current main
- Main SHA: `648502928c0426bd86334c7f3d4957d42f4162a7`.
- PR #260 merged at 2026-09-30 15:10 UTC; merge SHA above.
- Exact PR #260 head: `577bde3a751b7ca67b972cbe2179ec581836831b`.
- Exact-head CI for PR #260: both Python test jobs SUCCESS and Windows EXE build SUCCESS before merge.
- Repository: `AndreVazao/VazaoSovereignTrader`.

### Newly completed — venue health signage (PR #258)
- Added `PC_ENGINE/diagnostics/venue_health.py`.
- Added authenticated `GET /venue-health` endpoint.
- Cockpit displays configured venues/exchanges with GREEN / YELLOW / RED status:
  - GREEN: recent activity and minimum observation sample count met.
  - YELLOW: some data exists, but recency/sample evidence is insufficient for strong operational classification.
  - RED: no valid activity or feed is outside the operational freshness window; mark for review.
- Includes polling/WebSocket/research roles, sample counts, last activity and age.
- Added `tests/test_venue_health.py`.
- Safety: status is operational/data-quality evidence, not profitability assessment. RED never deletes/discards a venue automatically; any removal needs further review. No order submission changes.

### Newly completed — runtime evidence scorecard (PR #259)
- Added `PC_ENGINE/diagnostics/evidence_scorecard.py` runtime service.
- Added authenticated `GET /evidence-scorecard`.
- Cockpit shows presence/missing status for calibration, chronological walk-forward, regime walk-forward, cost stress and bootstrap evidence.
- Missing reports fail closed as MISSING.
- The scorecard cannot authorize REAL; `execution_authorized=false` by design.

### Newly completed — refresh PAPER evidence from cockpit (PR #260)
- Added `refresh_runtime_evidence_reports(config)` in `PC_ENGINE/diagnostics/evidence_scorecard.py`.
- Regenerates calibration, chronological walk-forward, regime walk-forward and OOS cost/bootstrap robustness reports from the completed PAPER outcomes ledger.
- Default report paths under configured radar data directory:
  - `hot_path_calibration.json`
  - `hot_path_walk_forward.json`
  - `hot_path_regime_walk_forward.json`
  - `hot_path_oos_robustness.json`
- Outcomes default path: `hot_path_outcomes.jsonl`, overridable with `radar.hot_path_outcomes_path`.
- Optional custom report paths: `radar.evidence_reports.calibration`, `walk_forward`, `regime_walk_forward`, `oos_robustness`.
- Added authenticated `POST /evidence-scorecard/refresh`.
- Cockpit has “ATUALIZAR EVIDÊNCIA PAPER” button.
- Added `tests/test_runtime_evidence_scorecard.py` and `tests/test_runtime_evidence_refresh.py`.
- If outcomes are missing, reports are generated as empty evidence artifacts; requirements remain unmet. This does not imply strategy failure; it means there is no accumulated evidence yet.
- All generated reports retain `paper_only=true`, `orders_submitted=false`, `execution_authorized=false`. No REAL gate changes and no orders are submitted.

### Historical branch / PR status at the PR #260–#261 handoff
- PR #260 was merged; no feature branch should be assumed active without checking GitHub.
- Latest completed implementation sequence: PR #258 venue health signage -> PR #259 runtime scorecard -> PR #260 explicit PAPER evidence refresh.
- PR #261 merged: updated this project context/continuation handoff. Documentation CI passed on exact head `9a6440a50f71e31d9934daa460ca7c5b4a57c1b7`; merge SHA `648502928c0426bd86334c7f3d4957d42f4162a7`.
- Before further coding, inspect live main, open PRs, and current CI. Keep one active implementation PR wherever practical.

### Immediate next engineering actions
1. Verify the documentation handoff PR and merge only if exact-head required CI is green.
2. Inspect runtime behavior/config path consistency for the evidence refresh endpoint and the venue-health source files; add/fix tests if necessary.
3. Connect venue status to richer economic evidence in later phases: latency, spread, data gaps, fee assumptions, slippage, lead/lag sample size and net PAPER outcomes. Keep operational feed health separate from profitability.
4. Ensure the runtime collector actually writes `hot_path_outcomes.jsonl` at the configured path, and that the scorecard's report paths align with the files produced in the current installation. Do not infer data exists merely because report files exist.
5. Continue accumulating PAPER-only evidence, then evaluate sample quality, OOS/walk-forward/regime stability and stressed costs. Do not claim a strategy is profitable without sufficient evidence.
6. Later create the mobile dashboard mockup as a presentation layer. User wants a polished, phone-friendly view with a clear green/yellow/red venue list and evidence/status panels. Do not let mockup work interrupt core engine hardening.
7. Never activate REAL or relax its gates. Explicit human authorization remains mandatory; no cloud deployment/spend without explicit authorization.

### User preferences and dashboard direction
- Communicate in Portuguese (Portugal), warm and direct; user calls assistant “irmão”.
- User wants autonomous progress on safe repository work and a copy/paste continuation prompt when a chat gets long.
- Dashboard should list the actual exchanges/platforms the trader is configured to use, not an invented fixed list. Green/yellow/red must be based on observed telemetry and clear rules.
- Red means “review/candidate to remove”, not automatic deletion. A healthy feed is not the same as a profitable venue; future economic classification must be separate.
- The future mobile view should include engine/PAPER state, P&L only when backed by real PAPER records, feed quality/latency, lead-lag evidence, OOS/walk-forward/regime coverage, learning status, alerts and explicit REAL LOCKED status until all gates are satisfied.

### Continuity prompt for the next chat
Continue the project `AndreVazao/VazaoSovereignTrader` in Portuguese (Portugal). First read `docs/PROJECT_CONTEXT.md` and verify live GitHub state; do not assume branches, PRs, or CI state from this note alone. Current verified main SHA at handoff: `648502928c0426bd86334c7f3d4957d42f4162a7`. PR #258 added exchange venue GREEN/YELLOW/RED operational health signage; PR #259 added a read-only PAPER evidence scorecard; PR #260 added authenticated `POST /evidence-scorecard/refresh` and a cockpit refresh button to regenerate calibration, walk-forward, regime walk-forward and OOS cost/bootstrap reports from completed PAPER outcomes. PR #260 exact-head Python test jobs and Windows EXE build all passed before merge. Continue autonomously with a dedicated branch and PR, inspect the evidence refresh path/config/collector integration, verify that outcomes are written to the same path the scorecard reads, then improve venue classification using separate operational-health and economic-performance evidence. Keep everything PAPER-only; never submit orders, activate REAL, bypass readiness/risk/RealModeGuard, create cloud resources or incur costs without explicit authorization. Merge only after exact-head required CI is green and the diff has no blockers. The user also wants a polished phone-friendly dashboard mockup later, with venue signage and trader status, but it must not interrupt core engine work.


## 16. Evidence path consistency audit — 2026-09-30

### Verified finding and fix — PR #263
- Current main after merge: `648502928c0426bd86334c7f3d4957d42f4162a7`.
- PR #263: https://github.com/AndreVazao/VazaoSovereignTrader/pull/263
- Merge commit: `648502928c0426bd86334c7f3d4957d42f4162a7`.
- Fixed a real configuration integration defect: the collector always wrote outcomes to `data_dir/hot_path_outcomes.jsonl`, even when `radar.hot_path_outcomes_path` was configured, while the refresh service read the configured override.
- Added a shared `PC_ENGINE/diagnostics/path_utils.py` resolver so relative configured paths are anchored to the repository root instead of depending on the process working directory.
- Applied consistent root-based path resolution to evidence report paths, the evidence refresh service, venue-health telemetry, and the cockpit `/market-data-health` and `/diagnostics` endpoints.
- Added tests for configured outcome path selection, relative data/report paths, and the market-data heartbeat endpoint with a relative configured data directory.
- Exact PR-head CI for `ea7d00ae5b25761f31433cc5d118887e11f2f303`: Python tests SUCCESS (run 36740419300); Windows EXE build and smoke test SUCCESS (run 36740419273). PR was mergeable/clean at merge.
- At this historical handoff, post-merge CI for `648502928c0426bd86334c7f3d4957d42f4162a7` was still running. It subsequently completed successfully on both Python tests and Windows EXE (runs 36740684028 and 36740683635).
- No changes to execution mode, Risk Engine, RealModeGuard, readiness/preflight/reconciliation, or REAL authorization. Reports remain PAPER-only; no orders were submitted and no cloud resources/costs were introduced.

### Repository housekeeping verified
- Closed stale PR #226 because its operational diagnostics endpoint/module were already present in main.
- Closed stale PR #253 because the chronological walk-forward module/tests were already present in main through later merged work.
- PR #243 remains open: `feat/lead-lag-oos-study`, head `71761c1fdc6ebfe4dd120bd32eb9d068138b8a01`. Its base SHA is old; do not merge without reviewing the diff against current main and rebasing/rebuilding its tests. Treat it as the only pre-existing feature PR, separate from the path-consistency fix.

### Next technical actions from this handoff (historical; see Section 17 for the current state)
1. Verify post-merge Python and Windows EXE CI on the exact main SHA.
2. Audit report readers/writers for corrupt UTF-8/JSON, timestamps, duplicate outcomes, insufficient samples and atomic-write recovery.
3. Harden venue-health parsing against malformed timestamps and nested telemetry structures.
4. Keep operational venue health separate from economic evidence (spread, fees, slippage, latency and PAPER lead/lag), and require sufficient sample counts.
5. Keep PAPER as the default and preserve every REAL gate. No cloud activation or spend without explicit authorization.


## 17. Current handoff — 2026-09-30, after PR #266

### Verified repository state
- Main SHA at the PR #266 handoff: `ec8eafb9d306a9146cdaeb329062fed1cc68363b` (historical; see Section 18 for current state).
- PR #264 merged: context and continuity documentation.
- PR #265 merged: defensive venue-health telemetry parsing. Merge commit `3786be983c0dcce1eabc2044b26b2102e915d710`; exact PR head `ca2d4febce1a4bba12a0919a5acdb29862223ab5`. Exact-head Python tests passed (run 36741856987) and Windows EXE build/smoke test passed (run 36741857149).
- PR #266 merged: resilient PAPER evidence ingestion and atomic report writes. Merge commit `ec8eafb9d306a9146cdaeb329062fed1cc68363b`; exact PR head `4a992b33729840ac23ee8fbd63ccd280e354c1d1`. Exact-head Python tests passed (run 36742870332) and Windows EXE build/smoke test passed (run 36742870298).
- At the time of this handoff, post-merge CI for `ec8eafb9d306a9146cdaeb329062fed1cc68363b` was still in progress. Later results and subsequent changes are recorded in Section 18.
- PR #243 was open at this historical handoff; its later review and closure are recorded in Section 18.

### PR #265 — venue health hardening
- JSONL files are read line-by-line as bytes; malformed JSON and invalid UTF-8 rows are skipped without hiding later valid rows.
- Nested snapshots/configuration and timestamps are validated defensively. Invalid/future timestamps do not count as valid recent activity or inflate the sample threshold.
- Only configured venue names are displayed. RED remains a review candidate, never an automatic deletion. Status is operational-only and does not imply profitability.

### PR #266 — PAPER evidence ingestion/report writes
- Calibration and chronological walk-forward readers now tolerate individual invalid UTF-8/JSON lines and continue processing valid records later in the ledger.
- Future timestamps are excluded from temporal calibration evidence and from chronological walk-forward records.
- Evidence scorecard loading now fails closed for malformed UTF-8/JSON, unexpected shapes and invalid/non-finite numeric fields.
- Added `PC_ENGINE/radar/report_io.py`: unique same-directory temporary file, JSON serialization, flush/fsync, then atomic replace. Failed writes clean up the temporary file and preserve the previous report. Calibration, chronological walk-forward, regime walk-forward, OOS robustness and scorecard writers use it.
- Added regression tests for corrupt input, future timestamps, malformed scorecard fields, full refresh with corrupt outcomes and preservation of prior reports after simulated replace failure.
- Safety remains unchanged: PAPER only, no order submission, no REAL promotion or gate bypass, no cloud provisioning/spend.

### Next engineering actions
1. Verify post-merge Python and Windows EXE checks for main SHA `ec8eafb9d306a9146cdaeb329062fed1cc68363b`.
2. Audit outcome identity/deduplication semantics so invalid first occurrences cannot suppress a later valid outcome with the same ID; preserve auditable duplicate/invalid counts.
3. Review PR #243 against current main. Either rebuild its per-relationship OOS study safely on a fresh branch or close it as superseded after confirming no unique useful behavior is lost.
4. Add a separate economic evidence dimension for venues (spread, fee assumptions, slippage, latency and PAPER lead/lag outcomes) only when samples are sufficient. Operational GREEN must never imply economic viability.
5. Continue PAPER accumulation and chronological OOS/regime/cost validation. Do not state profitability without adequate evidence.
6. Keep every REAL gate intact; no real orders, cloud resources, paid services or new costs without explicit authorization.


## 18. Current handoff — 2026-09-30, after PR #268

### Verified repository state
- Current main SHA immediately after PR #268 merge: `d85b75f7a7585fd8d8a71bcbd944ee151e0c5301`.
- PR #268 merged by squash: `fix: validate PAPER outcomes before deduplication`. Exact PR head: `5e0c116413a256440fcf21fa89d4e652a517faf0`; merge commit: `d85b75f7a7585fd8d8a71bcbd944ee151e0c5301`.
- Exact-head CI for PR #268 passed: Python tests run `36744031527` and Windows EXE build/smoke test run `36744031535`. The required checks `test` and `build-exe` were both completed/successful on the exact head SHA before merge.
- Post-merge Python and Windows EXE workflows for main SHA `d85b75f7a7585fd8d8a71bcbd944ee151e0c5301` were still queued/in progress at the last check (runs `36744277691` and `36744277832`). Verify both before declaring post-merge validation complete.
- No open PRs were present immediately after the merge. PR #243 was closed unmerged after review; its remote branch remains intact.

### PR #268 — outcome deduplication correctness
- Fixed a calibration bug where the first record reserved its identity before validation. An invalid/incomplete first occurrence could therefore suppress a later valid PAPER outcome sharing the same `outcome_id`.
- Required fields and finite metrics are now checked before reserving the identity. Invalid rows remain accounted for as invalid, while valid duplicates continue to be deduplicated.
- Added regression coverage for invalid-first / valid-later records with the same explicit identity. The valid row contributes to calibration; invalid and duplicate counters remain auditable.
- No changes to execution behavior, REAL gates, Risk Engine, RealModeGuard or order submission.

### PR #243 review outcome
- PR #243 (`feat: add chronological OOS study for lead-lag outcomes`) was reviewed against the hardened evidence pipeline and closed unmerged.
- Reason: the collector integration performs a full JSONL read/study (up to 100,000 records) inside `on_market_event`, potentially repeating heavy work on every market event and interfering with feed processing. Its UTF-8 text-mode loader also does not tolerate invalid UTF-8, unlike the hardened evidence readers.
- The per-relationship OOS analysis may still be useful. Rebuild it later on a fresh branch, based on current main, with robust line-by-line parsing, bounded/explicit refresh cadence, atomic report writes, chronological holdout and no REAL authorization. The closed PR's branch is retained as reference.

### Next engineering actions
1. Verify post-merge Python and Windows EXE runs `36744277691` and `36744277832` for main SHA `d85b75f7a7585fd8d8a71bcbd944ee151e0c5301`.
2. Rebuild per-relationship lead/lag OOS analysis safely, outside the per-market-event callback. Prefer integrating it with the explicit PAPER evidence refresh/report pipeline.
3. Continue the separate venue economic-evidence dimension (spread, fee assumptions, slippage, latency and PAPER lead/lag) only with adequate samples; operational GREEN must never imply economic viability.
4. Continue PAPER accumulation, chronological OOS/regime validation and stress-cost analysis. Do not claim profitability without sufficient evidence.
5. Preserve PAPER as default and every REAL gate. No real orders, cloud resources, paid services, secrets or new costs without explicit authorization.


## 19. Handoff — 2026-09-30, after PR #270

### Verified repository state
- Current main SHA after squash merge: `3cbd636aae75ffdaea232535dcdec4ecab46679e`.
- PR #270 (`feat: add relationship-level PAPER OOS evidence`) merged from exact head `1c61100db7cdfbf3540f1ce705a1edb88caf029f`; merge commit `3cbd636aae75ffdaea232535dcdec4ecab46679e`.
- Before merge, exact-head checks were green: Python test runs `36745730764` and `36745722415`, and Windows EXE build/smoke run `36745730758`. All reported success on the exact PR head SHA.
- Post-merge validation for main SHA `3cbd636aae75ffdaea232535dcdec4ecab46679e` is pending: Python run `36745981889` is in progress; Windows EXE run `36745981965` is queued. Verify both before declaring main fully validated.
- No open PRs were present immediately after the merge.

### PR #270 — per-relationship chronological OOS
- Added `PC_ENGINE/radar/hot_path_relationship_oos.py`, invoked only through the explicit evidence-refresh/report pipeline; no full JSONL study is run in `on_market_event`.
- Reads completed PAPER outcomes only (`status=COMPLETED`, `paper_only=true`, `orders_submitted=false`), validates finite metrics and timestamps, rejects future timestamps, tolerates malformed UTF-8/JSON lines, and deduplicates only after validating records.
- Produces a per-`symbol/leader/follower/direction/horizon` chronological train/test holdout, avoiding splits across equal timestamps. Reports sample sufficiency, means, median, positive rate, data-integrity counters and atomic JSON output.
- OOS intervals use deterministic moving-block bootstrap (minimum 500 replicates; unavailable below 8 test samples) rather than an IID normal approximation. Positive lower bound is only a candidate for further PAPER review, never a profitability guarantee or execution authorization.
- Integrated with `refresh_runtime_evidence_reports`, configurable `evidence_reports.relationship_oos` path, and the evidence scorecard. Missing/invalid reports remain fail-closed; `execution_authorized=false`, `paper_only=true`, and `orders_submitted=false`.
- Tests cover chronological splitting, equal-timestamp boundaries, corrupt input, invalid-first deduplication, sample thresholds, atomic report writes, configured paths and scorecard evidence presence. No changes to REAL gates, RealModeGuard, Risk Engine, preflight, reconciliation or order submission.

### Next engineering actions
1. Verify post-merge Python run `36745981889` and Windows EXE run `36745981965` for the exact main SHA above.
2. Continue the venue economic-evidence dimension separately from operational health: only configured/observed venues, and only enough PAPER samples for spreads, fees, slippage and lead/lag. GREEN operational health must not imply economic viability.
3. Add/verify an end-to-end path test from collector append to explicit refresh output using the same configured relative and absolute `hot_path_outcomes_path`; keep all expensive report generation out of market-event callbacks.
4. Continue chronological OOS, regime stratification and cost-stress accumulation. Do not declare profitability without adequate evidence.
5. Keep PAPER as default. Never submit live orders, enable REAL or bypass any gate. No paid/cloud resources or costs without explicit approval.


## 20. Handoff — 2026-09-30, after PR #272

### Verified repository state
- Current main SHA immediately after PR #272 merge: `64239b5fbd4b03c19ab98c592b7393d82d596c67`.
- PR #272 (`test: verify PAPER outcome path end to end`) merged by squash from exact head `7486bb47a655068864a0b137a6c4bb3086ea79b0`; merge commit `64239b5fbd4b03c19ab98c592b7393d82d596c67`.
- Exact-head Python test run `36746374511` passed.
- Post-merge main CI is pending at handoff: Python run `36746526064` is queued and Windows EXE run `36746526009` is in progress. Verify both against main SHA `64239b5fbd4b03c19ab98c592b7393d82d596c67`.
- No open PRs were present immediately after merge.

### PR #272 — collector-to-refresh path integration
- Added an end-to-end test using the same configured relative `hot_path_outcomes_path` for the collector's path resolver and the evidence refresh resolver.
- The test writes completed PAPER outcomes through the real `append_paper_outcomes` persistence function, invokes the explicit report refresh, and verifies the relationship OOS report consumed the exact same file and was written under the configured data directory.
- Both collector and refresh roots are isolated to a temporary directory; no production files or external services are touched. Execution authorization remains false.
- This complements the prior unit tests for relative/absolute path resolution and report generation. It does not move report generation into market-event callbacks.

### Next engineering action
- After post-merge CI is green, implement the separate venue economic-evidence dimension without conflating it with operational health. Use only configured/observed venues and adequately sampled PAPER data; include spreads, explicit fee assumptions, slippage, latency and relationship-level OOS evidence. No fabricated venue lists, no economic GREEN from health-only signals, and RED means review rather than automatic removal.
- Continue to preserve PAPER default, RealModeGuard, readiness/preflight, reconciliation, Risk Engine and all execution gates. No live orders, paid/cloud resources, secrets or costs without explicit approval.

## 21. Handoff — 2026-09-30, after PR #273 and venue economics implementation start

### Verified repository state
- PR #273 (documentation handoff after collector-to-refresh integration) merged by squash. Exact head `1681d3e821f7ed2d33edaecda29cfdcf569bc5cd`; merge commit `dc653064a5f91a34f54d12f959d2f361eb1db89e`.
- Exact-head Python tests passed for PR #273 (run `36746595551`).
- Before PR #273 merge, post-merge CI for parent main SHA `64239b5fbd4b03c19ab98c592b7393d82d596c67` completed successfully: Python run `36746526064`, Windows EXE build/smoke run `36746526009`.
- New post-merge CI for main SHA `dc653064a5f91a34f54d12f959d2f361eb1db89e` started as runs `36749711224` (Python) and `36749711208` (Windows EXE); verify final conclusions before treating the new main SHA as validated.
- Implementation branch `feat/venue-economic-evidence` started from this main SHA. The feature is not yet merged; continue with one PR and exact-head checks.

### Venue economic evidence — implementation in progress
- Added `PC_ENGINE/diagnostics/venue_economic_evidence.py`, a cold-path report built from completed PAPER outcomes only. It groups observed outcomes by configured follower venue, validates status/PAPER flags/finite net outcome/timestamps, rejects future records, tolerates malformed UTF-8/JSON lines, deduplicates, and emits integrity counters.
- The report distinguishes insufficient samples, non-positive chronological holdout mean, and a positive holdout mean that is only a review candidate. It records observed PAPER cost assumptions (fees, slippage, latency penalty) and explicitly marks spread as unavailable until valid bid/ask evidence exists.
- Integrated the report into explicit `refresh_runtime_evidence_reports` output with configurable `evidence_reports.venue_economic_evidence` path, `venue_economics_min_samples`, `venue_economics_min_oos_samples`, and `venue_economics_max_records`. This is intentionally not a REAL readiness gate or authorization signal.
- Tests added for configured venues only, positive/non-positive holdout behavior, insufficient samples, corrupt/future/non-PAPER inputs, cost summaries and refresh integration. Await CI to validate.
- No Supabase/Vercel resource, cloud deployment, paid service, credential, real order, or new spend was created.

### Next actions
1. Inspect the feature diff and verify Python tests and Windows EXE build/smoke test on the exact PR head SHA.
2. Fix any failing checks/review issues; merge only when required exact-head checks are green and the PR is clean/mergeable.
3. Verify post-merge Python and Windows EXE checks on the new main SHA.
4. Later, consider actual bid/ask spread evidence only if the collectors can record reliable bid/ask snapshots. Do not infer spread from trade prints.
5. Keep operational venue health separate from economic evidence. GREEN means operationally active, not profitable; a positive holdout mean is only a research candidate, never a promotion or execution authorization.
6. Preserve PAPER defaults, RealModeGuard, readiness/preflight, reconciliation, Risk Engine and all REAL gates. No cloud provisioning or costs without explicit authorization.

## 22. Handoff — 2026-09-30, after PR #274 venue economic evidence

### Verified repository state
- PR #274 (`feat: add separate PAPER venue economic evidence`) merged by squash. Exact PR head `8d3396250b26c9de2e43f7160079a21c33c50050`; merge commit/main SHA `f288905b229e9c24b1c9d64ddb936ce841c9c49c`.
- Exact-head PR checks passed on SHA `8d3396250b26c9de2e43f7160079a21c33c50050`: Python tests run `36750471740` and Windows EXE build/smoke run `36750471811`. Both required checks concluded success and PR was clean/mergeable before squash merge.
- Post-merge CI for main SHA `f288905b229e9c24b1c9d64ddb936ce841c9c49c` was started as Python run `36750719099` and Windows EXE run `36750719613`; verify both before declaring this main SHA fully validated.
- No open PRs immediately after PR #274 merge; documentation handoff branch `docs/handoff-after-venue-economics` is now being used to update this context.

### PR #274 — PAPER venue economic evidence
- Added `PC_ENGINE/diagnostics/venue_economic_evidence.py`, a cold-path report from completed PAPER outcomes, grouped by configured follower venue. Validates PAPER flags, finite realized net outcomes and timestamps, rejects future timestamps, tolerates corrupt UTF-8/JSON lines, deduplicates, and reports integrity counters.
- Reports sample sufficiency, chronological holdout mean/positive rate, and recorded fees/slippage/latency assumptions. A positive holdout mean is only `POSITIVE_OOS_CANDIDATE`, not proof of profitability or permission to trade; non-positive holdout and insufficient data remain explicit.
- Spread is deliberately `UNAVAILABLE_NO_BID_ASK_EVIDENCE`: the current trade-print feed does not provide trustworthy bid/ask snapshots, so no spread estimate is fabricated.
- Integrated with explicit `refresh_runtime_evidence_reports`; configurable report path `evidence_reports.venue_economic_evidence`, `venue_economics_min_samples`, `venue_economics_min_oos_samples`, and `venue_economics_max_records`. The loader retains a bounded set of valid outcomes and records evictions.
- Unit/integration tests cover configured venues only, cost summaries, positive/non-positive holdout, insufficient data, corrupted/future/non-PAPER records, and report generation. Exact-head CI passed.
- Economic evidence is separate from operational health and does not feed REAL readiness or authorize execution. PAPER only, `orders_submitted=false`, `execution_authorized=false`.

### Next engineering actions
1. Verify post-merge Python and Windows EXE checks for main SHA `f288905b229e9c24b1c9d64ddb936ce841c9c49c`.
2. Add the new venue economics report to the dashboard as a separate panel next to operational venue health, preserving the existing green/yellow/red operational signal and showing economic sample sufficiency independently.
3. Only add measured spread metrics after collectors reliably capture timestamped bid/ask data; never infer spread from trade prints.
4. Keep GREEN operational health distinct from profitability; positive OOS means candidate for further PAPER review only, never automatic venue promotion/removal or execution authorization.
5. Preserve PAPER defaults and every REAL gate. No Supabase/Vercel resources, deployments, paid services, credentials, live orders or costs without explicit authorization.

## 23. Handoff — 2026-09-30, dashboard venue economics integration in progress

### Verified baseline
- PR #275 (documentation handoff after PR #274) merged by squash with merge commit `d44c67f875df4c7d88d39389c10825da52f64551`.
- PR #274 venue economic evidence is merged. Its exact-head Python and Windows EXE checks passed; post-merge Python and Windows EXE checks on `f288905b229e9c24b1c9d64ddb936ce841c9c49c` both completed successfully.
- Feature branch `feat/dashboard-venue-economics` was created from the verified main after PR #275.

### Dashboard integration — implementation in progress
- Added authenticated read-only `GET /venue-economic-evidence`, which reads the configured `evidence_reports.venue_economic_evidence` file (or the default report path), returns `NOT_STARTED` when absent, and fails closed if the report is malformed or its PAPER/order/execution safety flags do not match expected invariants.
- Added a separate cockpit panel for PAPER venue economics, distinct from the operational GREEN/YELLOW/RED signal. It displays outcome/OOS sample counts, holdout net mean and recorded fee/slippage/latency assumptions. Positive OOS evidence is labelled as a candidate for review, never green/approved; spread is explicitly unavailable without bid/ask data.
- The existing explicit PAPER evidence refresh now reloads the economic panel. The panel is also read-only on page load; it does not trigger heavy report generation automatically.
- Added authenticated endpoint tests for missing token, configured report paths and fail-closed safety invariant validation. Python/Windows CI still needs to validate the exact PR head.
- No changes to trading execution, REAL readiness gates, RealModeGuard, Risk Engine, preflight or reconciliation. No Supabase/Vercel provisioning, deployment, spend, credentials or real orders.

### Next actions
1. Inspect the final diff, wait for exact-head Python and Windows EXE build/smoke checks, and fix any issues before merging.
2. Verify post-merge Python and Windows EXE checks on the new main SHA.
3. Keep economic signals separate from operational health and execution authorization. Do not estimate spread from trade prints.
4. Continue only with safe PAPER evidence improvements; do not provision cloud resources or incur costs without explicit authorization.

## 24. Handoff — 2026-09-30, after dashboard venue economics integration

### Verified repository state
- PR #276 (`feat: show venue economic evidence in dashboard`) merged by squash. Exact PR head `9ac706a26c446f68f008f2cb2145abdd31ae54e1`; merge commit/main SHA `6b5794c5ac4b770d9da5de44b159715766a0d28e`.
- Exact-head PR checks passed on `9ac706a26c446f68f008f2cb2145abdd31ae54e1`: Python tests run `36751325469` and Windows EXE build/smoke run `36751325456`.
- Post-merge CI for main SHA `6b5794c5ac4b770d9da5de44b159715766a0d28e` is running as Python run `36751581750` and Windows EXE run `36751581645`. Verify both before declaring this SHA fully validated.
- No open PRs were present immediately after PR #276 merge. The handoff update is being made on branch `docs/handoff-after-dashboard-economics`.

### PR #276 — dashboard economic panel
- Added authenticated, read-only `GET /venue-economic-evidence`; it reads the configured report path, returns `NOT_STARTED` when absent and returns 409 with fail-closed flags for malformed reports or invalid safety invariants.
- Added a separate cockpit panel for PAPER economics beside operational venue health. It shows sample counts, chronological holdout net mean and recorded fee/slippage/latency assumptions. Positive holdout mean is amber/review-candidate only; non-positive holdout is distinct from insufficient samples. No economic status is treated as operational GREEN or REAL authorization.
- The existing explicit PAPER evidence refresh refreshes the economic panel. Page load only reads the existing report and does not trigger expensive report generation.
- Endpoint tests cover authentication, configured relative report paths and rejection of invalid execution safety flags. Exact-head Python and Windows EXE checks passed.
- No trading behavior or REAL gates changed; no cloud resources, deployment, paid services, secrets or live orders were created.

### Next engineering actions
1. Verify post-merge Python and Windows EXE runs `36751581750` and `36751581645` on the exact main SHA above.
2. Next research improvement: only implement spread evidence if public collectors can capture valid timestamped bid/ask snapshots; trade prints alone are not enough.
3. Continue accumulating PAPER outcomes and require sufficient chronological OOS evidence before interpreting venue economics. Positive mean remains a candidate for review, not proof of profitability.
4. Keep operational status, economic evidence and REAL authorization as three separate concepts. Preserve all gates and do not provision Supabase/Vercel resources or incur costs without explicit authorization.

## 25. Handoff — 2026-09-30, after PR #277

### Verified repository state
- PR #277 (documentation handoff after dashboard venue economics integration) merged by squash; merge commit/main SHA `373b3ca588a6f2a0f2421d266600d0ceeb4b401d`.
- PR #276 dashboard integration exact-head checks passed: Python run `36751325469`, Windows EXE run `36751325456` on head `9ac706a26c446f68f008f2cb2145abdd31ae54e1`.
- Post-merge Python and Windows EXE checks for parent main SHA `6b5794c5ac4b770d9da5de44b159715766a0d28e` both succeeded (runs `36751581750` and `36751581645`).
- Current main SHA `373b3ca588a6f2a0f2421d266600d0ceeb4b401d` post-merge Python run `36751831415` and Windows EXE run `36751831289` are in progress; verify both before declaring current main fully validated.
- No open PRs were present immediately after PR #277 merge. This context refresh is on branch `docs/handoff-after-dashboard-panel`.

### Current product behavior
- The dashboard now shows operational venue health and PAPER venue economics in separate panels. The economics panel reads the report through authenticated GET `/venue-economic-evidence`; it does not refresh expensive reports on page load.
- The explicit PAPER evidence refresh regenerates the venue economic report and reloads the panel. Positive chronological holdout mean remains a review candidate only; insufficient samples and non-positive holdout are separately labelled.
- Spread remains unavailable until reliable timestamped bid/ask observations are collected. No trade-print-derived spread estimates are allowed.
- No changes to execution or REAL gates. No cloud resources, deployments, paid services, credentials or live orders.

### Next action
- Verify current main post-merge CI. Then evaluate whether a separately tested public bid/ask collector can safely gather top-of-book snapshots with freshness, rate-limit, reconnect and timestamp integrity controls. Do not conflate operational status, economic evidence or REAL authorization.

## 25. Handoff — 2026-09-30, bootstrap uncertainty for venue economic evidence

### Verified state
- PR #276 dashboard economic panel merged at `6b5794c5ac4b770d9da5de44b159715766a0d28e`; its exact-head Python and Windows EXE checks passed.
- PR #277 documentation handoff merged at `373b3ca588a6f2a0f2421d266600d0ceeb4b401d`; post-merge Python and Windows EXE checks both passed on that SHA (`36751831415`, `36751831289`).
- PR #278 documentation handoff merged at `fd02f7954628649571cd32cdee0918fed00f5988`. Post-merge Python run `36752233265` passed; Windows EXE run `36752233112` was still in progress at the last check. Verify its final conclusion.
- Current feature branch `feat/venue-oos-bootstrap-uncertainty` was created from `fd02f7954628649571cd32cdee0918fed00f5988`.

### Venue economics confidence intervals — implementation in progress
- The prior report called a positive chronological holdout mean a candidate even when the OOS sample was too small to estimate uncertainty. This change adds a deterministic moving-block bootstrap 95% interval, preserving short-range chronological dependence; fewer than 8 OOS observations yields an unavailable interval.
- `POSITIVE_OOS_CANDIDATE` now requires the interval's lower bound to be above zero. `NON_POSITIVE_OOS` requires the upper bound below zero. Intervals spanning zero become `UNCERTAIN_OOS`; too few OOS observations become `INSUFFICIENT_OOS_FOR_CI`.
- The dashboard panel is being updated to show the interval and distinguish uncertain evidence from non-positive or insufficient evidence. None of these statuses changes operational venue health or authorizes execution.
- Tests cover positive supported evidence, negative holdout, mixed/uncertain holdout, and too-small samples. Exact-head CI is not yet validated.

### Next actions
1. Verify the main Windows EXE run `36752233112` for SHA `fd02f7954628649571cd32cdee0918fed00f5988`.
2. Finish reviewing the feature diff and run exact-head Python tests plus Windows EXE build/smoke checks.
3. Merge only after all required checks succeed on the exact PR head and the PR is clean/mergeable; then verify post-merge CI.
4. Continue to keep PAPER evidence, operational health, and REAL authorization independent. Spread stays unavailable until valid timestamped bid/ask observations are actually collected and validated.

## 26. Handoff — 2026-09-30, venue OOS bootstrap uncertainty merged

### Verified repository state
- PR #279 (`feat: add bootstrap uncertainty to venue economics`) merged by squash. Exact PR head `d83438d1bb04d1e1951bf45ed7cd3d88e0e40329`; merge commit/main SHA `0e64d31fb805f92f8bd866720c1e10ee096342be`.
- Exact-head checks passed on PR #279 SHA: Python tests run `36752698057` and Windows EXE build/smoke run `36752697940`; PR was clean/mergeable before merge.
- Post-merge Python run `36752997010` and Windows EXE run `36752997208` were still in progress at handoff creation. Verify final conclusions before declaring this main SHA fully validated.
- No open PRs immediately after PR #279 merge. Documentation branch `docs/handoff-after-venue-oos-bootstrap` is being used to capture this handoff.

### PR #279 — more conservative venue economic evidence
- Venue economic evidence now computes a deterministic moving-block bootstrap 95% interval over chronological OOS PAPER outcomes, preserving short-range temporal dependence. Fewer than 8 OOS samples means the interval is unavailable.
- `POSITIVE_OOS_CANDIDATE` now requires the 95% interval lower bound to be above zero; `NON_POSITIVE_OOS` requires the upper bound below zero; an interval crossing zero is `UNCERTAIN_OOS`; too few OOS samples is `INSUFFICIENT_OOS_FOR_CI`.
- The dashboard shows the interval and distinguishes uncertain from non-positive or insufficient evidence. Even a positive supported interval is a candidate for further PAPER review only, never an execution or venue-promotion signal.
- Tests cover positive supported evidence, negative holdout, mixed/uncertain holdout, and insufficient OOS samples. Exact-head Python and Windows EXE checks passed.

### Next engineering actions
1. Verify post-merge Python and Windows EXE checks for main SHA `0e64d31fb805f92f8bd866720c1e10ee096342be`.
2. Research reliable top-of-book evidence before implementing spread reporting. `PC_ENGINE/market_events/websocket_collectors.py` parses bid/ask ticker observations for Binance, OKX and Coinbase, but the default `run_market_data_collector.py` currently uses the trade-only `WebSocketMarketRadar`. The separate L2 collector persists snapshots/deltas; deltas must not be mistaken for full book snapshots without stateful book reconstruction.
3. If implementing spread collection, use public ticker/top-of-book observations with venue/symbol, valid positive bid/ask, bid < ask, exchange/provider timestamp and local receive timestamp; cap/rotate persistence, tolerate corrupt lines, and report freshness/sample sufficiency. Do not change trade callback latency or introduce orders.
4. Keep operational health, economic evidence and REAL authorization separate. Preserve PAPER defaults and all existing gates. No Supabase/Vercel provisioning, deployments, paid services, credentials, live orders or spend without explicit authorization.

## 27. Handoff — 2026-09-30, public top-of-book spread evidence in progress

### Baseline
- PR #279 added deterministic moving-block bootstrap intervals for venue PAPER OOS evidence and was merged at `0e64d31fb805f92f8bd866720c1e10ee096342be`; exact-head Python and Windows EXE checks passed, and post-merge Python/Windows checks both passed on that SHA.
- PR #280 documentation handoff merged at `6f3e809b81fd3eb459213ab377e266884e4100d6`. Post-merge Python and Windows checks for that SHA were started; verify their final conclusions.
- Current branch `feat/top-of-book-spread-evidence` starts from main SHA `6f3e809b81fd3eb459213ab377e266884e4100d6`.

### Top-of-book spread collection — implementation in progress
- Added `PC_ENGINE/tools/run_top_of_book_collector.py`, a separate optional public-market observation process using existing ticker adapters for Binance bookTicker, OKX tickers and Coinbase ticker. It filters invalid/crossed markets, writes normalized ticker observations to `websocket_ticker_events.jsonl`, rotates one bounded backup, reconnects with backoff, and marks observations PAPER-only with orders/execution authorization false.
- Venue economic report now optionally reads the configured `evidence_reports.top_of_book` path (default `websocket_ticker_events.jsonl`) and computes mean quoted spread in bps from valid bid/ask pairs, only when the local receive timestamp is fresh and the minimum sample count is met. It rejects malformed, future, stale, crossed, non-PAPER-flagged or duplicate records and reports integrity counters.
- Defaults: 30-second freshness window, 20 valid observations required, and a bounded read of at most 100,000 records. Until the optional collector is run and enough valid data accumulates, spread remains unavailable/insufficient; do not infer it from trade prints.
- Dashboard now displays the measured spread and sample count only when the report marks spread evidence `AVAILABLE`; otherwise it displays the explicit unavailable/insufficient status.
- Added tests for Binance/OKX/Coinbase bid-ask parsing and spread report validity. Exact-head CI still needs to validate the branch.

### Safety and next actions
1. Inspect final diff and wait for exact-head Python tests plus Windows EXE build/smoke checks. Fix failures before merge.
2. Verify post-merge Python and Windows checks on the resulting main SHA.
3. The top-of-book collector is a separate opt-in process and is not automatically started by the trading runtime. No orders, credentials, private APIs, or REAL execution are involved.
4. Keep operational venue health, economic evidence and execution authorization independent. No cloud provisioning, deployments, paid services or spend without explicit authorization.

## 28. Handoff — 2026-09-30, public top-of-book spread collection merged

### Verified state
- PR #281 (`feat: collect public top-of-book spread evidence`) merged via squash at main SHA `05d8896ce29049a2d2f2e72d46557de8660f648a`.
- Exact-head checks on PR SHA `7a846e954ac54b0a78d10066b727acfc152c14b6` passed: Python tests run `36754312523` and Windows EXE build/smoke run `36754312460`.
- Post-merge Python run `36754653576` and Windows EXE run `36754653589` were still in progress at handoff creation. Do not call this main SHA fully validated until both finish successfully.

### Delivered in PR #281
- Added optional standalone public top-of-book collector `PC_ENGINE/tools/run_top_of_book_collector.py` using the existing public ticker adapters. It is not auto-started by the trading runtime. It writes normalized observations to `websocket_ticker_events.jsonl`, rotates one bounded backup, and retries failed connections with backoff.
- Fixed Binance `bookTicker` parsing for payloads without `e` event-type or `E` timestamp fields; added parser tests for Binance, OKX and Coinbase bid/ask observations.
- Venue economic evidence now optionally reads `evidence_reports.top_of_book` (default file `websocket_ticker_events.jsonl`) and calculates mean quoted spread in bps only from positive, non-crossed, fresh, deduplicated observations marked `paper_only=true`, `orders_submitted=false`, `execution_authorized=false`. Default max age 30 seconds, 20 observations minimum and 100,000-row bounded read.
- Added integrity counters and tests for malformed JSON, invalid/crossed quotes, non-PAPER rows, insufficient samples and end-to-end refresh integration. Dashboard shows measured spread and sample count only when evidence is available.
- The metric is quoted spread, not a complete executable trading cost estimate. It does not include a guaranteed fill, depth/market impact, fees, slippage or latency; these remain separate fields and require their own evidence.

### Safety and next steps
1. Verify post-merge Python and Windows EXE checks for SHA `05d8896ce29049a2d2f2e72d46557de8660f648a`.
2. If checks pass, next evaluate freshness/coverage diagnostics by venue and symbol, and ensure spread data is joined to the correct venue-symbol configuration without mixing symbols or stale data.
3. Keep the collector opt-in, bounded, public-data-only and separate from trading execution. No orders, credentials, REAL-mode changes, cloud provisioning, deployments, paid services or spend without explicit authorization.
4. Maintain separation between operational health, economic evidence, OOS uncertainty and execution authorization. Positive spread/OOS evidence is never permission to trade.


## 29. Handoff — 2026-09-30, top-of-book freshness/coverage diagnostics in progress

### Baseline
- PR #282 documentation handoff merged via squash at main SHA `35c0259fb56e499c7f5f5f376fa4cf6fe2d9abe0` after exact-head Python run `36754843073` completed successfully; PR was clean/mergeable.
- The public top-of-book collector from PR #281 remains optional, public-data-only and PAPER-only. It is not auto-started by the trading runtime.

### Current feature branch
- Branch: `feat/top-of-book-coverage-diagnostics`.
- Adds per-venue/per-symbol top-of-book coverage to the economic evidence report: valid observation count, last observation age, p50/p95 age and venue aggregate freshness.
- Stale observations remain excluded from spread evidence and coverage. Venue/symbol identities are kept separate; no aliases or symbols are mixed.
- Dashboard economics panel now surfaces symbol-level coverage and freshness alongside the existing spread metric, while keeping operational health and economic evidence separate.
- Added tests for venue-symbol coverage and freshness filtering. Exact-head CI still needs to validate the branch.

### Safety
- PAPER only; no order submission, REAL promotion, gate bypass, cloud provisioning, deployment, paid service or credential changes.

### Next actions
1. Validate exact PR-head Python tests and Windows EXE build/smoke.
2. Review the final diff and merge only if checks are green and PR is clean/mergeable.
3. Verify post-merge Python and Windows CI on the resulting main SHA.
4. Continue toward a genuinely installable PAPER-first Windows workflow; keep cloud activation and REAL execution explicitly gated.

## 30. Handoff — 2026-09-30, top-of-book operational heartbeat in progress

### Feature branch
- Branch: `feat/top-of-book-operational-heartbeat`, based on main SHA `23a06a492c2556835dfb9df8f0b4b94aeb30e0f0` after PR #283 was merged.
- Added operational state snapshots to `PublicWebSocketCollector`: connection attempts, message/event counts, last-event age, last error/close information and per venue-symbol state.
- The standalone top-of-book collector now writes an atomic `top_of_book_health.json` heartbeat alongside the bounded ticker evidence file. The heartbeat is refreshed every 5 seconds by default and records reconnect/collector/write counters.
- Health payloads remain explicitly PAPER-only with `orders_submitted=false` and `execution_authorized=false`.
- Added tests for collector operational snapshots and atomic heartbeat output.

### Safety / scope
- This is operational telemetry only. It does not auto-start the collector, submit orders, alter REAL gates, bypass readiness, create cloud resources, deploy or add paid services.
- The top-of-book collector remains a separate opt-in process; the trading runtime does not silently start it.

### Next actions
1. Validate exact-head Python and Windows EXE CI for this branch/PR.
2. Merge only after clean/mergeable PR and green required checks, then verify resulting main CI.
3. Use the new heartbeat as the source for a later dashboard feed-status layer: per exchange/platform, per symbol, connection state, last observation age, reconnects and data-write health.
4. Continue Windows PAPER resilience: clean installation, restart/recovery verification, bounded persistence and multi-day evidence accumulation. Keep operational health, economic evidence, OOS uncertainty and execution authorization separate.


## Current handoff — 2026-09-30, concrete browser PAPER surface

- PR #286 merged successfully at squash SHA `4fb21947f930021142c0b513f30097e3a6993080`.
- Exact-head CI for #286: Python tests run `36765400881` SUCCESS; Windows EXE run `36765400816` SUCCESS.
- Current implementation branch: `feat/browser-paper-adapter`.
- Existing repository browser execution work was preserved: `BrowserExecutionAdapter`, observed-target freshness safety and durable browser ledger remain separate and gated.
- Added `PC_ENGINE/execution/playwright_paper_surface.py` as the first concrete implementation of the transport-neutral surface contract.
- The new adapter supports headed/headless Chromium, optional persistent local profile, probe/observe feedback and deterministic PAPER BUY/SELL/CANCEL intent recording.
- The new adapter never clicks order controls, submits forms, calls private APIs or reports a simulated PAPER intent as an exchange fill.
- Added `tests/test_playwright_paper_surface.py` and `docs/EXECUTION_BROWSER_ADAPTER.md`.
- Next action: exact-head Python/Windows CI, inspect diff, then merge only if clean/green. After integration, add venue-specific browser observation/feedback safely; keep real submission behind existing execution/risk/readiness/RealModeGuard gates. Then implement Desktop and Android bridges separately.


## Current handoff — 2026-09-30, execution surface dashboard signalling

- PR #287 merged to main at `020e6ca15c8025ea405a98da5520876cb91e46ab` after exact-head Python SUCCESS (`36770762998`) and Windows SUCCESS (`36770762627`).
- Post-merge main CI is running for the merged SHA; do not infer completion until exact SHA results are checked.
- Current branch: `feat/execution-surface-dashboard`.
- Added read-only `/execution-surfaces` catalogue backed by `PC_ENGINE/diagnostics/execution_surface_catalog.py`.
- Dashboard now has a dedicated `Superfícies de execução` panel showing WEB_BROWSER, DESKTOP_APP, ANDROID_APK and HUMAN surface metadata when configured.
- The catalogue is deliberately configuration-only: `live_probe=false`; it cannot submit orders, probe private accounts or authorize REAL.
- Added tests and `docs/EXECUTION_SURFACE_DASHBOARD.md`.
- Next action: wait for post-merge main CI on `020e6ca...`, then validate exact-head CI for this branch. If green, merge. The following branch should connect persistent `ExecutionSurfaceStatus`/adapter feedback to the dashboard, exposing connection state, last feedback age, reconnects and data-write health while keeping operational health separate from economic evidence, OOS uncertainty and execution authorization.


## Current handoff — 2026-09-30, persistent execution surface feedback

- PR branch: feat/persistent-execution-surface-status.
- Base main was 6c78910956b90f73b5a8fc16d427bdf1b47010cf; post-merge Python and Windows checks on that main SHA both completed SUCCESS.
- Added PC_ENGINE/execution/surface_feedback_store.py: bounded local JSONL feedback persistence with atomic writes, retention cap, latest per venue/surface, feedback age, operational state, reconnect transitions and write-health telemetry.
- Extended PlaywrightPaperConfig with optional feedback persistence and connected browser adapter feedback to the store.
- Extended execution_surface_catalog to merge persistent transport telemetry into the existing read-only dashboard catalogue without inventing configured venues.
- Dashboard now shows connection state, last feedback age, reconnects, persistence/write health and source.
- Added unit tests for bounded persistence, stale classification, reconnect counting and browser feedback persistence.
- Added docs/PERSISTENT_EXECUTION_SURFACE_STATUS.md.
- Safety remains unchanged: all feedback is PAPER-only; no orders are submitted; execution authorization remains false; operational health is not economic/OOS/Risk/REAL evidence.
- Exact-head CI must validate this branch before merge. After merge, verify main CI on the resulting SHA.
- Next engineering sequence after merge: Desktop local bridge, then Android ADB/emulator/device bridge, both reusing the same transport feedback contract/store; continue Windows PAPER restart/recovery and bounded multi-day evidence.


## Handoff — 2026-09-30, Windows-first desktop PAPER local bridge

- PR #289 merged by squash at main SHA `145dd17f498a09853ba1dbacd5cbe41ffcf9a787`. Exact-head Python and Windows checks on #289 passed before merge.
- PR #290 is the active desktop bridge branch `feat/desktop-paper-local-bridge`, based on that main SHA; current head will be recorded after the final documentation commit.
- Added `PC_ENGINE/execution/desktop_paper_surface.py`: Windows-first local desktop surface adapter using a configured executable, local subprocess launch, process observation and optional read-only Windows UI Automation window-title inspection through optional `pywinauto`.
- Desktop CONNECT only launches the explicitly configured local application. OBSERVE/PROBE return deterministic operational feedback. BUY/SELL/CANCEL are PAPER intent records only: no order controls are clicked, no forms submitted, no private APIs called and no exchange fill is claimed.
- Reuses `ExecutionSurfaceFeedbackStore` for bounded local persistence and dashboard telemetry; all records remain PAPER-only and execution authorization remains false.
- Added `tests/test_desktop_paper_surface.py` and `docs/EXECUTION_DESKTOP_ADAPTER.md`.
- Next: validate exact-head Python and Windows EXE checks for PR #290; merge only when clean/mergeable and all required checks pass. Then verify post-merge main CI. Android ADB/emulator/device bridge follows, reusing the same surface contract and feedback store.


## Review update — 2026-09-30, desktop PAPER bridge hardening

Live GitHub verification at review time:
- Main remains at `145dd17f498a09853ba1dbacd5cbe41ffcf9a787` (PR #289 squash merge).
- PR #290 is open on `feat/desktop-paper-local-bridge`; the initially reviewed head was `0027640692ec50b990e79a2d3cd907f8eb1686be`, clean/mergeable, with Python test and Windows EXE checks successful on that exact SHA.
- Code review found cases not covered by the first green CI: process creation could be reported as connected even if the process exited immediately; an existing directory could be accepted as an executable path; OBSERVE feedback persistence used a generic probe request ID rather than the caller's request ID; process-name matching could be ambiguous.
- Hardened `PC_ENGINE/execution/desktop_paper_surface.py`: executable path must be a file; fast process exits are reported DOWN with the exit code; OBSERVE preserves the request ID in persisted feedback; Windows process-name observation uses CSV image-name exact matching and POSIX uses `pgrep -x`.
- Added regression tests for fast process exit, request-ID correlation in persisted feedback, and directory-as-executable rejection.
- Updated `docs/EXECUTION_DESKTOP_ADAPTER.md` to clarify process-liveness semantics and limits. These observations remain operational-only and do not prove exchange authentication, economic performance or permission to trade.
- The hardening commits were pushed to this same PR branch: adapter fixes `68e759a3425b62b9247a436b1bafa6123aa1448d` and `00fa540e46e2d58fe390b1c32ff474b02a05cfa0`, regression tests `05d9071f646e5d924ae10b26b1dda6db36b1e407`, adapter docs `3dd4b7c0fc368625954bce8ff72cc40d39f18752`, and context update `8dcda5f15835f84db657b823138861247cd8cab2`. A final request-ID correction was made in `00fa540...`; all CI must be checked against the resulting live PR HEAD after this context update. Do not merge based on any earlier SHA's green checks.
- Android bridge remains the next feature only after #290 has passed exact-head CI, been reviewed, merged, and the resulting main SHA has successful post-merge Python and Windows checks.
- PAPER-only safety unchanged: no order controls clicked, no forms submitted, no private exchange APIs called, no REAL authorization, no cloud resources or paid services.



## Desktop bridge final review — 2026-10-01

- Repository context was read from `main` at SHA `145dd17f498a09853ba1dbacd5cbe41ffcf9a787` before continuing.
- PR #290 remains the dedicated branch `feat/desktop-paper-local-bridge`, targeting `main`; do not infer its current HEAD from this note—query GitHub immediately before merge.
- The exact prior reviewed HEAD `c48d0b35d42bd59b2587210bd37ca4db1babe324` passed Python tests (PR run `36778539991`), Windows EXE (PR run `36778539998`) and Python push CI (`36778532171`). These checks do not cover subsequent changes below.
- Additional review hardening: commit `ff80161c5719a995a62c39f3b26cf139e29c9995` prevents repeated CONNECT from launching another child while the adapter's child is alive and removes raw UI window titles from persisted feedback; only a boolean title-filter match is retained.
- Regression tests were added in commit `93fedf247d577b9c2587a7cd5afd697dba870972` for duplicate CONNECT and window-title redaction. Adapter semantics were documented in commit `845b9b8b7b6ba29b2bbc1c37c743e527200ac559`.
- Final review requirements remain: inspect the complete diff; wait for both Python and Windows EXE checks to pass on the exact final PR HEAD; confirm the PR is open, mergeable and conflict-free; squash merge with expected HEAD SHA; then verify Python and Windows checks on the resulting `main` SHA.
- No merge has been performed at this checkpoint. Android bridge remains deferred until the Desktop PR and post-merge CI are complete.
- Safety: PAPER-only; no order UI interactions, private APIs, REAL authorization, cloud resources, paid services, or automatic runtime startup. Window titles are not stored verbatim; process-liveness evidence is operational only.


## Handoff — 2026-10-01, Android ADB PAPER bridge in progress

### Verified baseline (supersedes earlier desktop handoff status above)
- PR #290 (Windows-first desktop PAPER local bridge) was squash-merged to `main` at `24c28f86af3af8880792524f1fd3849ea307c945`.
- Post-merge Python tests passed: run `36811401254`, https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/36811401254 .
- Post-merge Windows EXE build/smoke passed: run `36811401232`, https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/36811401232 .
- Android work is isolated on `feat/android-adb-paper-bridge`, based on that verified main SHA.

### Android implementation
- Added `PC_ENGINE/execution/android_adb_paper_surface.py` with `AndroidAdbConfig` and `AndroidAdbPaperSurfaceAdapter`, reusing the existing transport-neutral contract and bounded feedback store.
- Read-only ADB operations: resolve adb, run `adb version`, enumerate `adb devices -l`, optionally inspect a configured package process with `adb shell pidof`.
- Explicit states include `ADB_UNAVAILABLE`, `NO_DEVICE`, `DEVICE_UNAUTHORIZED`, `DEVICE_OFFLINE`, `MULTIPLE_DEVICES`, `APK_NOT_CONFIGURED`, `APP_NOT_OBSERVED`, `APP_OBSERVED`, and `COMMUNICATION_ERROR`.
- Configurable command timeout, optional device serial/package, persistent request-correlated feedback and bounded retention. Raw device serials and raw ADB output are not persisted in feedback details.
- `CONNECT` is observation-only; it does not install or launch an APK. BUY/SELL/CANCEL are PAPER intent records and never invoke ADB or interact with the Android UI.
- Added `tests/test_android_adb_paper_surface.py` and `docs/EXECUTION_ANDROID_ADB_ADAPTER.md`, covering missing ADB, empty device list, unauthorized/offline/permission states, malformed output, timeouts, multiple devices, package/app states, request correlation and no ADB invocation for PAPER intents.

### Validation gates and next steps
1. Review the exact current PR diff and run Python tests plus Windows EXE build/smoke on the final PR HEAD.
2. Fix all failures and re-run checks; merge only when the PR is open, clean/mergeable, and all required exact-head checks pass.
3. After merge, verify both Python and Windows checks on the resulting `main` SHA.
4. Do not provision SDK/ADB, install drivers/APKs, enable developer options, authorize devices, or perform any cloud/paid action automatically. These remain explicit local user actions.
5. Keep PAPER as default. No order submission, private API use, credential/OTP/session capture, MFA/CAPTCHA bypass, REAL-mode changes, risk/readiness gate bypass, or automatic trading-runtime startup.


## 31. Handoff — 2026-10-01, Android ADB PAPER bridge merged and verified

### Verified repository state
- Main SHA: `d412b52b75a4dee52985c37a2b41ff085059b48e`.
- PR #291 (read-only Android ADB PAPER bridge) was squash-merged: https://github.com/AndreVazao/VazaoSovereignTrader/pull/291
- Exact PR-head checks on `605fcd4c79d5da91ac90a7c509efe6b0dbd75e38` passed:
  - Python tests run `36814308848`: SUCCESS.
  - Windows EXE build/smoke run `36814313304`: SUCCESS.
- Post-merge checks on the exact resulting main SHA `d412b52b75a4dee52985c37a2b41ff085059b48e` passed:
  - Python tests run `36814698151`: SUCCESS.
  - Windows EXE build/smoke run `36814698203`: SUCCESS.
- No open PRs were present after the merge. No cloud resources or paid services were created.

### Current execution surface adapters
- Browser PAPER adapter, persistent feedback store/dashboard catalogue, Windows desktop PAPER bridge, and Android ADB PAPER bridge are present on main.
- Desktop and Android actions remain observational/PAPER-only. Android CONNECT does not install or launch APKs; BUY/SELL/CANCEL only record PAPER intent.
- Surface feedback is operational telemetry only and never grants execution authorization or proves exchange authentication, economic quality, or profitability.

### Next engineering focus
1. Audit the runtime integration of browser/desktop/Android adapters and their feedback paths. Confirm which adapters are instantiated by the app versus currently being library components, and do not add automatic device control or trading-runtime startup.
2. Harden feedback persistence health reporting: the dashboard constructs its own feedback-store instance, so process-local write-error counters may not reflect write failures from another adapter instance or prior process. Define and test a truthful durable/observable health contract before showing a green status.
3. Continue Windows PAPER restart/recovery verification and bounded multi-day evidence collection. Report missing/stale evidence explicitly; never infer readiness from file existence alone.
4. Keep all changes PAPER-only. Never submit orders, activate REAL, bypass readiness/preflight/reconciliation/Risk Engine/RealModeGuard, provision cloud resources, deploy, or incur costs without André's explicit authorization.
5. For each feature, use a dedicated branch and PR; inspect the exact final diff and exact-head CI, merge only when clean/mergeable and required checks are green, then verify Python and Windows EXE checks on the resulting main SHA.


## 32. Handoff — 2026-10-01, execution-surface runtime wiring audit

### Scope
- Baseline verified main SHA: `3892b9c23d9cd7152570f7561f1c2958fce0fcdc`.
- Post-merge Python tests run `36815891620`: SUCCESS.
- Post-merge Windows EXE build/smoke run `36815891648`: SUCCESS.
- The runtime audit does not start browsers, desktop applications, ADB devices, APKs, or trading runtimes.

### Truthful dashboard/runtime signal
- The execution-surface catalogue now exposes an explicit `adapter_runtime_audit` inventory for WEB_BROWSER, DESKTOP_APP, and ANDROID_APK.
- Each configured venue identifies its concrete PAPER adapter implementation.
- `runtime_wiring=FEEDBACK_SEEN` is emitted only when persisted runtime feedback exists for that venue/surface.
- `runtime_wiring=NOT_OBSERVED` and `library_only=true` make the absence of runtime feedback explicit; configuration alone is not presented as an active adapter.
- The audit is observational telemetry only and does not imply authentication, execution authorization, profitability, or readiness.

### Validation
- Added catalog tests covering both library-only/configuration state and persisted runtime-feedback evidence.
- PAPER-only guarantees remain unchanged: no order UI interaction, no private API calls, no APK installation/launch, no order submission, and no REAL-mode changes.


## 33. Handoff — 2026-10-01, explicit execution-surface adapter registry

- Baseline main SHA: `f2205920763d98f3635db53f1672e5b92e160312`, after PR #294 and its post-merge Python/Windows verification.
- Added `PC_ENGINE/execution/surface_adapter_registry.py` as the single explicit registration point for the PAPER browser, desktop and Android adapters.
- The dashboard/catalog audit now distinguishes:
  - `adapter_registered=true`: a concrete adapter implementation is registered for the surface.
  - `adapter_instantiated=false`: the catalogue itself has not instantiated or started a transport.
  - `runtime_wiring=FEEDBACK_SEEN`: persisted runtime feedback exists, but this remains evidence of observed transport telemetry rather than proof of a specific adapter instance.
  - `runtime_wiring=NOT_OBSERVED`: no persisted runtime feedback was observed.
- The registry exposes a controlled `instantiate_adapter()` path for future runtime wiring. Instantiation alone does not probe, launch, connect or submit an order.
- Tests verify all supported surfaces are registered and that constructing the adapters does not create feedback files or start a transport.
- This change is observational/structural only. It does not alter execution authorization, readiness, Risk Engine, reconciliation or RealModeGuard.
- PAPER-only guarantees remain unchanged: no exchange order submission, no private API trading, no credential persistence, no automatic browser/desktop/ADB startup.


## 34. Handoff — 2026-10-01, explicit execution-surface runtime lifecycle

- Baseline main SHA: `4c35528c6f6358bea13db2a3f7fdc039df746556`; post-merge Python and Windows verification for PR #295 both passed on this exact SHA.
- New branch: `feat/explicit-surface-runtime-lifecycle`.
- Added `PC_ENGINE/execution/surface_runtime.py` with an explicit PAPER-only lifecycle manager.
- Lifecycle states distinguish REGISTERED, INSTANTIATED, PROBED, CLOSED and PROBE_FAILED.
- Instantiation delegates to the explicit adapter registry but does not call probe/observe/execute and therefore does not start a browser, desktop process or ADB operation.
- Probing is a separate explicit call. The runtime snapshot records actual in-process instances and feedback state without treating them as execution authorization.
- Added `tests/test_surface_runtime.py` covering inert instantiation, explicit probing and close lifecycle.
- Added `docs/EXECUTION_SURFACE_RUNTIME.md`.
- Safety remains PAPER-only: no order submission, no private trading API, no automatic runtime startup, no credential persistence and no changes to readiness/Risk Engine/reconciliation/RealModeGuard.


## 35. Handoff — 2026-10-01, explicit application runtime lifecycle integration

- Baseline main SHA: `57ccca2c870cb8d628052cf8343286b3c11e3d6a`; post-merge Python and Windows checks both passed on that exact SHA before this feature started.
- Added `PC_ENGINE/execution/surface_runtime_manager.py` as the application-owned bridge between configuration and the explicit PAPER lifecycle manager.
- The manager is instantiated when the Flask application is created, but it contains no adapters until an explicit lifecycle request is made.
- Added explicit API lifecycle endpoints:
  - `GET /execution-surfaces/runtime`: reports actual in-process lifecycle records.
  - `POST /execution-surfaces/runtime/instantiate`: explicitly creates one configured PAPER adapter instance.
  - `POST /execution-surfaces/runtime/probe`: explicitly performs transport observation for one instantiated runtime.
  - `POST /execution-surfaces/runtime/close`: explicitly closes one runtime.
- Lifecycle control endpoints require the existing `trade_paper` scope; the read-only snapshots remain under `read_private_state`.
- Existing `browser.platforms` remains supported. A new optional `execution_surface.platforms` map can configure WEB_BROWSER, DESKTOP_APP and ANDROID_APK with shared feedback persistence defaults.
- The dashboard catalogue now accepts the actual runtime snapshot and reports `adapter_instantiated`, `runtime_id`, `runtime_state` and `IN_PROCESS_*` wiring only when a real in-process lifecycle record exists. CLOSED records are not presented as active instances.
- No automatic browser launch, desktop process launch or ADB invocation was introduced. Probe remains the first explicit operation allowed to touch a transport.
- All lifecycle APIs remain PAPER-only: no order submission, private trading API, credential persistence, readiness/Risk Engine/reconciliation/RealModeGuard bypass, cloud resource or paid-service creation.
- Added tests for inert manager construction, explicit browser instantiation without probing, desktop/Android config construction, fail-closed missing configuration and truthful catalogue runtime overlay.
- Added `docs/EXECUTION_SURFACE_RUNTIME_INTEGRATION.md`.


## 36. Handoff — 2026-10-01, runtime lifecycle identity hardening

- Baseline main SHA: `0409e019be3f28fda7c132631ff17187f96f1964`; Python and Windows post-merge checks for the previous integration were green before this feature.
- Hardened `ExecutionSurfaceRuntime` so a `runtime_id` is process-lifetime unique: a CLOSED runtime cannot silently reuse the same identity and overwrite historical lifecycle state.
- Added an adapter surface-binding check immediately after registry instantiation; any adapter reporting a surface different from the requested surface fails closed before the runtime is recorded active.
- Hardened `ExecutionSurfaceRuntimeManager.build_adapter_config()` to reject a configured venue when its declared `surface` conflicts with the requested surface. This prevents accidentally constructing a desktop/Android adapter from a browser-configured venue (or vice versa).
- Added regression tests for runtime-ID reuse, adapter surface mismatch and configured surface mismatch.
- No transport is started by these checks; all changes remain PAPER-only and observational. No order path, credentials, readiness, Risk Engine, reconciliation or `RealModeGuard` behavior was changed.


## 37. Handoff — 2026-10-01, explicit runtime health/staleness
- Added observational runtime health to \`PC_ENGINE/execution/surface_runtime.py\`.
- Health is derived only from explicit probe feedback timestamps: \`NEVER_PROBED\`, \`FRESH\`, \`STALE\`, \`PROBE_FAILED\`, \`CLOSED\`.
- Snapshot now reports \`feedback_age_ms\`, \`stale\`, \`last_feedback_at_ms\`, and an explicit health policy. Default stale threshold is 30 seconds and can be configured with \`execution_surface.runtime_health_stale_after_ms\`.
- \`ExecutionSurfaceRuntimeManager\` owns the configuration bridge; negative thresholds fail closed.
- \`execution_surface_catalog.py\` exposes runtime health/staleness without inferring health from configuration or adapter registration.
- No background heartbeat, automatic probe, reconnect, restart, or execution authorization was introduced.
- Recovery remains explicit and runtime IDs remain process-lifetime unique.
- Health is deliberately separate from authentication, market-data quality, strategy readiness, reconciliation, Risk Engine, and \`RealModeGuard\`.
- Tests cover never-probed, fresh, stale, probe-failed, closed, configuration, and catalog semantics.


## 38. Handoff — 2026-10-01, instalação pronta para recolha pública de market data
- Adicionado public market-data bootstrap em PC_ENGINE/radar/public_market_data_bootstrap.py.
- O bootstrap verifica ticker + OHLCV público por venue/símbolo e aplica o Data Quality Gate antes de produzir market_data_bootstrap.json.
- Adicionado CLI PC_ENGINE/tools/run_market_data_bootstrap.py e script Windows scripts/verify_public_market_data.ps1.
- O bootstrap é explicitamente público/read-only: não usa credenciais privadas, balances, autenticação ou ordens.
- A configuração de exemplo passa a observar BTC/USDT, ETH/USDT, BNB/USDT, SOL/USDT e DOGE/USDT nos WebSockets públicos Binance/Coinbase/OKX.
- verify_pc_install.ps1 verifica também a presença do bootstrap e do collector contínuo.
- O collector WebSocket existente continua separado do PC Engine e grava health + eventos + aprendizagem PAPER.
- A instalação operacional passa a ter sequência clara: setup -> verify install -> verify public market data -> install Windows autostart.
- Nada nesta fase ativa REAL ou altera os gates de Risk Engine, reconciliation, readiness ou RealModeGuard.


## 39. Handoff — 2026-10-01, one-click Windows installer + operator file exchange

This feature adds a distributable Windows installation path intended to replace the multi-step first-install PowerShell sequence for normal users.

### Windows installer

- `installer/VazaoSovereignTrader.iss` defines an Inno Setup installer.
- `scripts/build_windows_installer.ps1` builds two frozen executables:
  - `VazaoSovereignTrader.exe` — PC engine, with Playwright Chromium bundled for the browser execution surface.
  - `VazaoSovereignTrader-MarketData.exe` — continuous public/read-only market-data collector.
- `.github/workflows/windows-installer.yml` builds the installer in GitHub Actions and uploads a single `.exe` artifact.
- The installer is user-local under `%LOCALAPPDATA%\\VazaoSovereignTrader` and does not require administrator elevation.
- The installer creates Windows logon tasks for the engine and market-data collector and starts the engine after installation.
- Configuration is preserved on upgrades; `config.local.json` is only created from the example when it does not already exist.
- Runtime remains PAPER/read-only; installation never creates exchange credentials, submits orders or enables REAL execution.

### Operator file exchange

Two explicit folders are created below the installed runtime:

- `data/operator_exchange/INBOX`: operator/mobile -> PC.
- `data/operator_exchange/OUTBOX`: PC -> operator/mobile.

The authenticated API exposes only these folders through:

- `GET /operator-files`
- `POST /operator-files/upload` (INBOX only, bounded upload size)
- `GET /operator-files/<folder>/<filename>`

Path traversal is rejected and arbitrary filesystem paths are never exposed. The mobile cockpit now has file exchange controls; Android uses the system document picker for upload/download targets. The downloaded OUTBOX file can therefore be saved to a user-selected phone location and then attached/shared from the phone.

### Scope

This is deployment/operator infrastructure only. It does not change the execution authorization chain. The architecture remains PAPER-first and preserves readiness, reconciliation, Risk Engine and `RealModeGuard` boundaries.


## 40. Handoff — 2026-10-01, Windows installer bundle-size hardening

The first merged installer pipeline produced a Windows Actions artifact too large for the connected artifact handoff limit. The installer is being adjusted so Playwright Chromium is bundled once as a separate `ms-playwright` directory instead of being embedded inside the frozen engine executable.

- Build installs Chromium to `installer/build/ms-playwright`.
- The Inno Setup package installs that browser bundle under the application directory.
- Frozen `PC_ENGINE/main.py` sets `PLAYWRIGHT_BROWSERS_PATH` to the installed bundle path before importing the engine.
- The goal is a normal downloadable setup artifact while retaining offline-first installation and avoiding a separate browser download on the operator's PC.
- This remains PAPER/read-only and does not change execution authorization.
- The exact-head Windows installer artifact must pass build and smoke tests, and its size must be checked before the package is considered ready for handoff.


## 41. Handoff — 2026-10-01, Android first-pairing and reconnect foundation

- Baseline main SHA: `e4c7b1398a228b72e5a0fea21efccfc465fb77f4`; post-merge Python tests and Windows EXE (including installer job) are green on that exact SHA (runs 36839565488 and 36839565481).
- Branch: `feat/android-first-pairing-reconnect`.
- Android cockpit now loads and saves the PC endpoint in its private app data after a successful connection; only the endpoint is persisted, never the local API token.
- Existing polling provides retry attempts while the app is running, with explicit offline/reconnect status text.
- Added `scripts/pair_android_usb.ps1`: requires exactly one authorized Android device, supports optional APK install, and creates a temporary ADB reverse tunnel for port 8765. It never reads/prints tokens and does not bypass Android user authorization.
- Added `docs/ANDROID_FIRST_PAIRING.md` and updated the mobile README to explain USB bootstrap, LAN setup, Tailscale remote access, endpoint persistence and current limitations.
- Important limitations remain explicit: no cryptographic one-time pairing challenge/device revocation yet; no Android Keystore-backed token persistence; the operator must enter the token again after a fresh app process; Tailscale installation/sign-in remains user-driven; USB reverse is temporary only.
- No direct Internet port forwarding, cloud provisioning, private exchange API, order submission or REAL-mode changes.
- Next work after CI/review: implement PC-approved one-time pairing and revocable device identity with Android Keystore-backed secret storage, then a guided LAN/Tailscale connection diagnostic.


## 42. Handoff — 2026-10-01, Android APK dependency compatibility repair

- Android CI on PR #304 exposed a build failure in python-for-android's pure-Python dependency installation: it resolved a CPython 3.14 Android wheel for `charset-normalizer`, then pip rejected that wheel in the build environment. The failure was confirmed from the exact workflow job logs.
- Removed the explicit `requests` and `charset-normalizer` app requirements and migrated the mobile cockpit's HTTP calls to Python's standard-library `urllib`, including JSON requests/responses and multipart file upload. This avoids the problematic requests dependency resolver path and keeps Android networking dependency-light.
- The change is on `feat/android-first-pairing-reconnect`; do not merge until the Android APK workflow, Python tests and Windows EXE/installer workflow pass on the exact same PR head.
- This is a transport implementation change only: API token remains in memory and is not persisted; only the successful PC endpoint is saved in app-private storage. No trading execution, exchange credentials, public port forwarding or REAL-mode changes.


## 43. Handoff — 2026-10-01, Android USB bridge merged and post-merge CI verified

- Verified live GitHub main HEAD: `2b9351de72e21f3920e4b01000b704514c4412f5`.
- PR #304, `feat(android): add USB first-pairing and reconnect foundation`, merged by squash into main at the above SHA. PR: https://github.com/AndreVazao/VazaoSovereignTrader/pull/304
- Exact PR-head SHA before merge: `d61124fb97cf05e2c0b208e5bbb78715220d5149`. Python tests, Windows EXE, and Android APK workflows completed successfully on this SHA. The Windows workflow also completed the installer job successfully.
- Post-merge CI is now verified green on exact main SHA `2b9351de72e21f3920e4b01000b704514c4412f5`: Python tests, Windows EXE, and installer all completed with success. Runs: https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/36895961808 and https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/36895961777
- Android mobile cockpit persists only the PC endpoint in app-private storage after a successful connection; the control token is not persisted and must be entered again after a fresh app process. HTTP transport uses Python standard-library urllib to avoid the python-for-android dependency resolution failure.
- `scripts/pair_android_usb.ps1` requires exactly one authorized ADB device, optionally installs a configured APK, and establishes a temporary `adb reverse` tunnel for local bridge port 8765. USB debugging is still user-authorized; no credentials are read or printed.
- Explicitly unimplemented: cryptographic one-time pairing challenge, revocable per-device identity, Android Keystore token storage, and guided LAN/Tailscale diagnostics. The current USB tunnel is temporary and does not itself provide a complete pairing protocol.
- Safety unchanged: PAPER is default; no order submission, no exchange credentials, no public port forwarding, no cloud provisioning, and no REAL-mode gate changes.
- Next engineering step: create one dedicated feature branch/PR for PC-approved one-time pairing, revocable device identity, Android Keystore-backed secret storage, and tests for replay, expiry, unauthorized device, revocation, reconnect, and malformed requests. Keep all secrets out of source/logs. Do not claim hardware validation until tested against a real authorized Android device and Windows PC.
- The main context file previously lagged behind the live repository; this handoff must be merged through a dedicated documentation PR rather than direct edits to main.


## 44. Secure Android device pairing — implementation branch opened 2026-10-01

Current implementation branch: `feat/android-revocable-device-pairing`, based on main SHA `1f882c28ba2cb104d936d425f91a2c3dc9ec5b9a`. Do not treat this work as merged or hardware-validated until its PR, exact-head CI, review, merge, and post-merge CI are complete.

Files added/changed in this branch:
- `PC_ENGINE/core/mobile_pairing.py`: local JSON registry; five-minute one-time challenge; explicit approval state; SHA-256 token hashes; random per-device bearer tokens; atomic writes and cross-process locking; active/revoked state; restricted scopes `read_private_state`, `trade_paper`, and `respond_human_interaction`; throttled last-seen persistence.
- `PC_ENGINE/api/server.py`: owner-token-protected challenge creation/status/completion, device listing, and server-side revocation routes. Device tokens authenticate as separate principals; malformed pairing-store state fails device auth closed while retaining owner-token recovery.
- `MOBILE_APP/secure_token.py`: Android Keystore AES-GCM encryption/decryption of the device token; fails closed off Android and never writes plaintext.
- `MOBILE_APP/main.py`: pairing UI, temporary owner-token use, approval status check, Keystore persistence, local token forgetting, and UI-level block on REAL actions for paired device tokens.
- `scripts/approve_mobile_pairing.py`: explicit local-console approval requiring selected device, code from Android, and typed `APROVAR`.
- `scripts/revoke_mobile_device.py`: explicit local-console revocation requiring selected device and typed `REVOGAR`.
- Tests: `tests/test_mobile_pairing.py`, `tests/test_mobile_pairing_api.py`, `tests/test_mobile_secure_token.py`.
- `docs/ANDROID_FIRST_PAIRING.md`: setup, pairing, revocation, limitations, and hardware-validation status.

Security invariants:
- Pairing challenges expire after five minutes and cannot be completed twice.
- The raw device token and confirmation code are not persisted; only the device-token SHA-256 digest is stored.
- Device tokens have only `read_private_state`, `trade_paper`, and `respond_human_interaction` scopes. The last scope permits responding to an explicit PC-originated human prompt only; it does not grant prompt creation, owner settings, `trade_real`, or exchange-account management. Source-mode registry path is `PC_ENGINE/data/mobile_pairing`; the packaged EXE defaults to `data/mobile_pairing` beside the EXE.
- PC console approval is separate from mobile challenge creation and requires the six-digit code shown on the phone.
- Android token persistence uses a non-exportable AES-GCM key in Android Keystore; storage failure triggers a server revocation attempt and no plaintext fallback.
- The existing owner token is never saved in mobile config. It is required temporarily to initiate and complete pairing.
- `ESQUECER` removes local material only; server-side revocation is separate and is provided by the PC console helper.
- No public port forwarding, cloud provisioning, exchange credential handling, order submission, or REAL-mode gate modification.

Review points before merge:
- Confirm Android python-for-android packaging can import `secure_token.py` and that Pyjnius Java-array / AndroidKeyStore calls work on a real supported device.
- Check route authorization and response semantics, malformed/corrupt registry handling (including owner-token recovery), cross-process writes, challenge expiry, replay, revocation, and scope restriction.
- CI must run Python tests, Windows EXE, installer, and Android APK on the exact PR head SHA. These checks and physical Android validation are not yet claimed as complete.
- Keep PAPER as default and do not claim end-to-end pairing validated until an authorized physical Android device and Windows PC have completed the flow.


## 45. Handoff — 2026-10-01, secure Android pairing review continuation

- PR #306 remains open: https://github.com/AndreVazao/VazaoSovereignTrader/pull/306
- Implementation branch: `feat/android-revocable-device-pairing`. Before this context-only update, latest implementation/docs fix SHA was `c118d1c65ee9a3e159a6cda0d3cdbe638466d0c8`; use live GitHub for the exact current head after this commit.
- Exact-head Python checks passed on `4fa07d244124af8ba1ae48556059d6da7686e7dc`. The docs correction that removes contradictory pre-pairing instructions triggered a new CI cycle; Python, Windows EXE/installer, and Android APK checks on the final head must be verified before merge.
- The Windows EXE build job succeeded on the previous head, but the installer subjob was still running. Android APK build was still running. Do not infer success from jobs on older SHAs.
- Review found and corrected stale wording in `docs/ANDROID_FIRST_PAIRING.md`: the owner token remains non-persistent, while the paired device token is encrypted with Android Keystore; no plaintext fallback exists.
- Added hardening tests for five-minute challenge expiry, corrupt registry fail-closed behaviour, and recovery of owner-token authentication when the pairing registry is corrupt. The latest Python suite passed on the implementation SHA before the docs-only fix.
- Remaining review: inspect exact final diff, confirm all required exact-head checks green, ensure PR mergeable, squash merge, then verify main SHA and post-merge CI. Physical Android/Windows pairing validation remains unperformed until a real authorized device completes the flow.
- No REAL-mode changes, cloud resources, public port forwarding, exchange credentials, or live orders are authorized or introduced.


## 46. Verified handoff — 2026-10-01 UTC

### PR #306 — secure revocable Android pairing
- Merged by squash after exact-head checks passed.
- PR head: `dffd04b925c58fca6c53b3239c9b48052eb93915`.
- Merge commit / current main at branch start: `82865d584d5d81daabfcee4a9f42dd73f4b77448`.
- Exact-head CI passed: Python tests (run 36918083737), Android APK (run 36918083729), Windows EXE/installer (run 36918083616).
- Post-merge Python and Windows workflows were queued at the time of verification; check their final status on merge SHA before declaring post-merge CI complete.
- Physical Windows + Android pairing / OEM Keystore validation remains unperformed.

### Current implementation branch — Android ADB bridge hardening
- Branch: `feat/android-adb-device-bridge`, created from main after PR #306 merge.
- Existing adapter: `PC_ENGINE/execution/android_adb_paper_surface.py`; runtime manager is explicitly inert until instantiate/probe calls.
- Changes in progress: reject mismatched surface actions instead of treating them as Android actions; give direct probe/observe calls unique correlation IDs; add regression tests and `docs/ANDROID_ADB_BRIDGE.md`.
- Android ADB operations remain read-only, bounded by subprocess timeouts, and use `shell=False`. No automatic install/launch, no UI interaction, no live orders, no REAL authorization.
- Exact branch head after initial code/test changes must be read live from GitHub. Wait for exact-head Python and Windows CI, inspect final diff, create PR, and merge only if checks pass and no blocking defect.
- After merging this bridge-hardening PR, verify all post-merge workflows and update this context with the actual SHA/results.


## 47. Verified handoff — 2026-10-02 UTC

### PR #307 — Android ADB PAPER bridge hardening
- PR: https://github.com/AndreVazao/VazaoSovereignTrader/pull/307 — merged by squash.
- Implementation head before merge: `08f893f9f4bdb42c2f9f3602b2328a3402d770dd`.
- Merge commit and current main at this handoff: `54caed8d584f09c75aca50a6b836425a7e525610`.
- Exact-head PR Python tests passed: run 36920600519. Exact-head Windows EXE and installer passed: run 36920600487.
- Post-merge Python tests passed on main SHA `54caed8d584f09c75aca50a6b836425a7e525610`: run 36921375392.
- Post-merge Windows EXE and installer passed on main SHA `54caed8d584f09c75aca50a6b836425a7e525610`: run 36921375538.
- Verified main SHA directly from GitHub. At verification time there were no open pull requests.
- Code changes: mismatched non-ANDROID_APK surface actions are rejected before ADB invocation; probe/observe request IDs are unique; regression tests and `docs/ANDROID_ADB_BRIDGE.md` added.
- Safety boundary unchanged: ADB bridge is read-only operational telemetry, no APK installation/launch, no UI automation/order submission, PAPER-only, no REAL authorization.
- PR #306 secure revocable Android pairing is also merged at predecessor main SHA `82865d584d5d81daabfcee4a9f42dd73f4b77448`; physical Android/Windows pairing and Android Keystore/OEM validation remain unperformed.

### Next actions
1. Continue from this exact main SHA and create a dedicated feature branch/PR for the next bounded implementation task.
2. Prefer reliability and testability work for continuous PAPER data collection/research; inspect the current code and tests before choosing the change.
3. Preserve fail-closed risk/readiness/RealModeGuard boundaries, no silent runtime start, no secrets, no cloud costs, and no REAL order submission.
4. Require exact-head CI and post-merge CI verification; physical device/emulator validation remains an explicit outstanding item.


## 48. Handoff — 2026-10-02 UTC: bounded PAPER market-data persistence

- PR #308 merged by squash; merge commit/current main at start of next implementation: `76b745cb9295f4168d6c9c3a2b60fff1c443fea7`.
- PR #308 exact-head Python CI passed: run 36961284224. PR #307 post-merge Python and Windows EXE/installer passed on predecessor main SHA `54caed8d584f09c75aca50a6b836425a7e525610` (runs 36921375392 and 36921375538).
- PR #309 (`feat/bounded-top-of-book-persistence`) merged by squash as `cabd98b20d49eeba924eb6f776bbd2ab775e7f4d`.
- Exact-head Python tests passed: run 36961681763. Windows EXE and installer build/smoke tests passed: run 36961681739, both on head `aaa9319ea1ecd9461aabe01320cb02097fde390e`.
- The collector now drops a serialized top-of-book record that exceeds the configured byte cap without modifying existing output, increments `oversized_tickers_ignored`, and keeps normal output/backup rotation bounded. Regression tests cover oversized drops and rotation caps.
- This is observational/PAPER-only; no exchange execution, order submission, risk controls, REAL authorization, or service auto-start changed.
- Post-merge CI on resulting main SHA `cabd98b20d49eeba924eb6f776bbd2ab775e7f4d` was queued at handoff; verify Python and Windows EXE/installer workflows to completion.
- Physical Android/Windows pairing and Android Keystore/OEM validation remain outstanding.


## 49. Verified handoff — 2026-10-02 (PR #311)

### Current main and CI
- PR #311: https://github.com/AndreVazao/VazaoSovereignTrader/pull/311
- Purpose: reject malformed top-of-book ticker values without allowing numeric conversion failures to escape validation.
- Merged commit / current main at handoff: `364ee150bcfe29e073d6ce8905099fdd6ccfe394`.
- Exact PR head: `ad33958798977562de7fc3114a7347e0bb272537`.
- Exact-head Python tests: run 36964990001 SUCCESS.
- Exact-head Windows EXE and installer: run 36964989999 SUCCESS.
- PR #310 post-merge Python run 36963300302 SUCCESS on main `b9d0a148c3496e4af577664e8b62b56405b3ca50`.
- PR #310 post-merge Windows EXE/installer run 36963300317 SUCCESS on main `b9d0a148c3496e4af577664e8b62b56405b3ca50`.
- Post-merge CI for PR #311 on `364ee150bcfe29e073d6ce8905099fdd6ccfe394` must be checked after this handoff; the PR-triggered exact-head CI above is green.

### Code change
- Added `_is_valid_top_of_book(event)` in `PC_ENGINE/tools/run_top_of_book_collector.py`.
- Rejects non-numeric bid/ask, NaN/infinity, non-positive bid, ask <= bid, malformed/missing fields and non-positive/invalid local receive timestamp.
- Regression tests cover malformed bid, non-finite values, invalid market values, invalid timestamp and valid numeric-string inputs.
- Invalid records are discarded before serialization; PAPER-only collection semantics remain unchanged.
- No order submission, REAL-mode authorization, secrets, cloud provisioning or auto-start changes.

### Platform execution capability — explicit gap, do not overstate
- `PC_ENGINE/execution/surface_adapters.py` defines shared surfaces and actions for WEB_BROWSER, DESKTOP_APP and ANDROID_APK, including BUY/SELL/CANCEL action kinds and shared feedback structures.
- `AndroidAdbPaperSurfaceAdapter` currently performs bounded, read-only ADB observation. CONNECT/OBSERVE only probe; BUY/SELL/CANCEL record PAPER intent and do not interact with app UI or submit orders.
- ADB docs explicitly state there is no APK installation/launch, UI interaction, private API call or order submission. Physical Android/emulator/OEM validation remains outstanding.
- Do not claim that browser/desktop/Android order execution is complete merely because surface abstractions or a dashboard exist. Inspect the live implementation and tests before each capability claim.

### Next actions
1. Verify post-merge Python and Windows EXE/installer workflows on commit `364ee150bcfe29e073d6ce8905099fdd6ccfe394`.
2. Continue one implementation PR at a time. First inspect current platform-runtime registry, authenticated endpoints, browser/desktop adapters, RealModeGuard/Risk Engine and order reconciliation code to establish actual supported paths.
3. Build a capability matrix per venue and surface: observe; authenticated state; order preview; PAPER submission/simulation; cancel/replace; fill/balance reconciliation; timeout/unknown-outcome recovery; supported REAL pathway. Mark unimplemented items honestly.
4. Implement one safe, testable platform capability per branch/PR. Keep Android auth/MFA/CAPTCHA and anti-bot boundaries intact; never store exchange credentials in code/logs.
5. REAL execution remains disabled unless the existing independent readiness, preflight, risk, RealModeGuard, operator authorization and reconciliation gates are all satisfied. Do not enable it as part of platform-interaction work.


## 50. Platform reconnaissance inventory — implementation PR in progress

### Latest verified main / browser execution semantics
- PR #313: https://github.com/AndreVazao/VazaoSovereignTrader/pull/313 — merged by squash as `fd34043a974d93f1549751e9668da3d9a808bb6a`.
- Exact PR head: `6e2a29db4c19c32bbb1240bc485c0e374ea65389`; Python run 37008766071 SUCCESS; Windows EXE/installer run 37008766213 SUCCESS.
- Post-merge Python run 37009849727 and Windows EXE run 37009849783 were still in progress at handoff; verify both against the resulting main SHA before closing this item.
- Browser terminal outcomes now preserve FILLED/PARTIAL/CANCELLED/REJECTED distinctions and retries do not blindly resubmit after a durable prior submission.

### New capability in branch `feat/platform-reconnaissance-inventory`
- Added `PlaywrightPaperSurfaceAdapter.inspect_current_page()`, an explicit, read-only inventory of visible page headings, buttons, navigation labels, form count and visible input-type counts.
- The inventory does not click controls, navigate automatically, read input values, cookies/storage, balances, positions or credentials. It reports only the page origin, bounds labels, and redacts common email/long-number patterns.
- The report explicitly marks account data as not read and execution authorization as false. It states that balances, assets, permissions, market availability and fee details remain UNKNOWN until independently verified.
- Added regression tests for inventory output, disconnected state, and excluding URL paths/query strings.
- This is only a reconnaissance primitive for the currently open page. It does not yet traverse all platform areas, inspect private account data, or wire a full audit into the cockpit. Do not claim those capabilities are complete.
- Safety: PAPER-only; no order submission, no REAL gate changes, no credentials or cloud resources.

### Next steps
1. Finish exact-head Python and Windows EXE/installer CI for the reconnaissance PR; inspect the final diff and merge only when all required checks are green.
2. Verify post-merge workflows on the resulting main SHA.
3. Continue toward a structured platform audit with explicit evidence states (CONFIRMED / UNKNOWN / BLOCKED / NOT_SUPPORTED) for account balances/assets, permissions, market types, order types, fees, limits, and execution/reconciliation capability. Use official authenticated APIs where available; browser inspection remains read-only and must not infer private account facts from UI labels.
4. Wire audit results to a user-visible dashboard only after the schema and source-of-truth semantics are tested.
5. Preserve human handling for MFA/CAPTCHA/anti-bot and any permission grants. Never request broad permissions merely to make a feature appear available. REAL remains behind existing independent gates.


## 51. Opportunity discovery, native platform tools, and capital ladder

### PR #314 — read-only browser reconnaissance merged
- PR: https://github.com/AndreVazao/VazaoSovereignTrader/pull/314
- Merge commit / resulting main SHA: `2261776ddaf989bb4b62b71c8362a9d16e0c8e44`.
- Exact PR head: `c911f16a6528b70e35c6a58b87babb1701d57707`; Python tests run 37010181701 SUCCESS and Windows EXE run 37010181970 SUCCESS.
- Post-merge Python run 37011986996 was IN_PROGRESS and Windows EXE run 37011987035 QUEUED at the time this context was edited; verify both on resulting main SHA before claiming post-merge CI passed.
- `PlaywrightPaperSurfaceAdapter.inspect_current_page()` inventories visible UI structure only. It is not a full site crawler and does not read balances, account assets, credentials, input values, cookies or storage.

### New opportunity/capital design
- Added `docs/OPPORTUNITY_DISCOVERY_AND_CAPITAL_LADDER.md` on branch `docs/opportunity-discovery-capital-ladder`.
- Scope: native exchange bots, copy trading, official promotions/rewards, fee reductions, eligibility, net economics, evidence statuses, and the owner's illustrative 1 -> 10 -> 100 -> 1,000 per-platform capital ladder.
- Treat reward codes and campaigns as time-limited and eligibility-bound; no assumption of daily guaranteed rewards. Prefer official sources and current in-account verification.
- Capital ladder is a configurable planning target, not an instruction to transfer/trade automatically. Account for fees/minimums, locked funds, open positions, custody/venue risk, transfer reconciliation and net equity.
- No duplicate/abusive reward claims, evasion of platform rules, fabricated codes, or use of extra accounts to bypass per-user limits. No real-money action solely because a balance target is reached.
- All new REAL trading, copy-trading, native bot activation, reward actions with economic obligations, and transfers remain behind explicit operator approval plus the existing readiness, preflight, Risk Engine, RealModeGuard, operator-authentication and reconciliation gates.

### Next steps
1. Finish post-merge Python and Windows EXE/installer workflows on `2261776ddaf989bb4b62b71c8362a9d16e0c8e44`.
2. Review and open a docs PR for `docs/opportunity-discovery-and-capital-ladder` content (branch name `docs/opportunity-discovery-capital-ladder`) after validating the complete diff.
3. Next implementation PR: typed opportunity schema/evidence states and unit tests; do not combine real trading or transfer execution into discovery work.
4. Continue one implementation PR at a time: official-source discovery, account/region eligibility, net-value calculations, dashboard shortlist, PAPER evaluation, then platform-specific adapters with explicit permission and reconciliation semantics.


## 52. Master roadmap and durable agreements — 2026-10-02

- Added on branch `docs/master-roadmap-continuity`: `docs/MASTER_ROADMAP_AND_AGREEMENTS.md`.
- This document consolidates the north-star objective, user agreements, safety rules, independent evidence dimensions, platform reconnaissance requirements, opportunity discovery, capital ladder, PAPER/REAL promotion policy, dashboard requirements, browser/desktop/Android boundaries, security/recovery expectations, repository workflow, implementation backlog and a copy/paste continuity prompt.
- Companion document: `docs/OPPORTUNITY_DISCOVERY_AND_CAPITAL_LADDER.md`, merged by PR #315.
- Main SHA verified before this documentation branch: `753b6f7a6b0eac3f1e1aa0b8a1e583429321cdad`.
- PR #315 merge SHA: `753b6f7a6b0eac3f1e1aa0b8a1e583429321cdad`. Exact-head Python workflow run 37012132630 reported SUCCESS. No post-merge workflow run was returned by the queried PR-run endpoint; verify current main CI before asserting all checks are green.
- PR #314 post-merge workflows were pending at the prior handoff and must be rechecked against current main before reporting complete.
- Scope remains documentation/continuity only. No trading, transfers, cloud provisioning, paid services, deployment or REAL activation were authorized.
- Next engineering step after this documentation PR: implement a typed opportunity schema/evidence-state model with provenance/expiry validation and unit tests; discovery must have no execution side effects.
- Keep this section synchronized with live GitHub after merge. Do not treat this branch's snapshot SHA as the future main SHA.


## 53. Opportunity registry implementation — 2026-10-02

- PR #316 merged: https://github.com/AndreVazao/VazaoSovereignTrader/pull/316
- Merge/resulting main SHA: `43eba2a94dd490e89b997300a422a8b7e62c15b0`.
- Exact-head Python tests for PR #316: run 37013424748 SUCCESS on `bad22836a43cbd87fc68e57f713479e2bb1afe8a`. The first run 37013306941 also succeeded on the prior head `2bf3ed54feb88d0b3db777d802307ed199a819e0`.
- Post-merge Python run 37013578362 on main SHA `43eba2a94dd490e89b997300a422a8b7e62c15b0`: SUCCESS.
- Post-merge Windows EXE run 37013578643 was still IN_PROGRESS at the time of this update; recheck before claiming all post-merge workflows are green.
- Current implementation branch/PR: `feat/opportunity-registry-schema`, PR #317 https://github.com/AndreVazao/VazaoSovereignTrader/pull/317 (not yet merged). Always query the live PR head SHA before merge; this context snapshot is not authoritative for later commits.
- Added `PC_ENGINE/opportunity/registry.py`: typed opportunity categories/statuses, validated status transitions, source provenance and timestamp checks, expiry handling, positive-net-estimate validation, append-only JSONL persistence, idempotent identical writes, and hard invariants `paper_only=true` / `execution_authorized=false`.
- Added `tests/test_opportunity_registry.py` for provenance, timestamp/state validation, expiry, no-action invariants, persistence, malformed JSONL rows and rejection of initial states other than DISCOVERED.
- Added `docs/OPPORTUNITY_REGISTRY.md`; updated the master roadmap's Track B and progress notes.
- No platform source ingestion, account probing, dashboard integration, transfer execution or REAL behavior is connected to this registry.
- PR #317 is already open; the latest safety fix requires a fresh exact-head CI run. Next: inspect the final PR diff and verify Python tests and Windows EXE/installer on the latest head; fix any failures before considering merge. Keep source allowlisting, automatic expiry sweeps and official ingestion for later steps.


## Current handoff — official source ingestion hardening (2026-10-02)

- Main baseline for this branch: `a5ae90a8af4f46b4b4ac98ff1e05610547836f4d`.
- Prior draft PR #322 was based on an older main and marked unmergeable. The hardened implementation is now on clean branch `fix/official-source-ingestion-security`, based on main SHA `a5ae90a8af4f46b4b4ac98ff1e05610547836f4d`, in PR #324: https://github.com/AndreVazao/VazaoSovereignTrader/pull/324. Exact-head CI and mergeability remain to be verified.
- Security changes: reject IP literals and obvious local/reserved development hostnames; require valid multi-label DNS names; enforce path-segment prefix boundaries; reject percent-encoded/backslash/dot-segment paths; reject all cross-origin redirects, even to another allowlisted host; validate caller-supplied `now_ms` as a positive integer and reject booleans.
- Added mocked tests for malformed/local hosts, path boundary bypasses, encoded traversal, and invalid timestamps. Do not claim tests pass until exact-head GitHub Actions confirms.
- Residual limitation: this code does not pin DNS answers or check resolved addresses against private ranges. Configure only reviewed public official hosts and consider egress controls before accepting untrusted source definitions.
- Scope remains read-only and opt-in. No account access, registry writes, parsing, dashboard wiring, orders, transfers, reward claims, bot activation, cloud resources, paid services or REAL-mode changes.


## Verification checkpoint — 2026-10-02

- Latest code and test changes before this documentation checkpoint: `015beb9d512d9f466929a1c9556327354c1d4299` on PR #324.
- PR #324 is open and was reported mergeable against current main. Branch comparison: 12 commits ahead, 0 behind at that checkpoint.
- Exact-head GitHub Actions runs on that code/documentation revision: Python tests run `37057690703` (IN_PROGRESS) and Windows EXE/installer run `37057690699` (IN_PROGRESS). These results were not yet final; recheck after this documentation-only commit because the head SHA will change.
- PR #322 is closed as superseded by #324. Do not merge either draft unless current exact-head checks pass and the diff has no blocking issues.
- Final security scope includes same-origin-only redirects: cross-origin redirects are rejected even if the target host is also allowlisted. Tests cover this boundary.


## Post-merge verification — 2026-10-02

- PR #324 (https://github.com/AndreVazao/VazaoSovereignTrader/pull/324) was squash-merged after exact-head checks completed successfully.
- Merged commit on main: `5e6c32543e217bec8081387b6de20589f92eec1f`; PR head tested: `b055703256f5ed5c3a0e010c9beb2ce1a6652967`.
- Exact PR-head CI: Python tests run `37057829953` SUCCESS; Windows EXE/installer run `37057829970` SUCCESS, including EXE smoke test and installer smoke test.
- Changed files: bounded source-ingestion module, mocked security regression tests, source-ingestion safety contract, and updates to this context and master roadmap.
- This supersedes the earlier checkpoint in this file that listed the workflows as IN_PROGRESS. No post-merge workflow runs were returned by the PR-triggered workflow lookup; do not infer post-merge CI from that absence.
- Remaining explicit security limitation: DNS answers are not pinned or checked against private address ranges. Configure only reviewed public official hosts; consider network egress restrictions and DNS/IP validation before any untrusted source definitions are accepted.
- Safety scope unchanged: discovery-only, read-only, opt-in, PAPER-only; no registry writes, account access, trading, transfers, reward claims, bot activation or REAL-mode authorization.


## Next security increment — DNS preflight (2026-10-02)

- Branch `fix/source-ingestion-dns-preflight` adds a fail-closed DNS preflight before opening a source request. It rejects resolution errors, empty/invalid answers, and any non-global address in the answer set, including mixed public/private answers.
- Mocked regression tests cover loopback, mixed public/private results and DNS failures; exact-head CI is required before merge.
- Important limitation: this is not DNS pinning. urllib may resolve the hostname again when connecting, leaving a time-of-check/time-of-use window. Keep only reviewed public source definitions; a future transport-level pinned-IP connection must preserve TLS hostname verification/SNI and be paired with egress restrictions.
- No execution behavior changes: read-only discovery only, PAPER-only, execution unauthorized.


## DNS pinned transport increment — 2026-10-02

- The next security increment is implemented on branch `fix/source-ingestion-pinned-transport`: the validated DNS address is now used for the actual TCP connection, eliminating the earlier urllib DNS re-resolution/TOCTOU gap for this fetch path.
- TLS keeps the approved hostname as SNI/certificate-verification identity. Ambient HTTP(S) proxy configuration is disabled for this security-sensitive fetch path and proxy tunneling is rejected.
- Regression tests cover the validated-IP dial and hostname-preserving TLS handshake boundary.
- Exact-head Python and Windows CI remain mandatory before merge. Host/network egress restrictions remain defense-in-depth.


## USB Android validation — 2026-10-10

- Redmi `2510DRA23E`, Android 16 / SDK 36, is connected and authorized over ADB. Installed package is `pt.andrevazao.vazaosovereigntrader` version 0.4.0 (versionCode 1024400).
- `adb reverse tcp:8765 tcp:8765` is active. PC `/health` returns HTTP 200 in PAPER mode.
- A temporary diagnostic API process is running on `127.0.0.1:8765` only, with PAPER auto-start disabled and REAL disabled in the in-memory config; the engine itself was not started. This is not a persistent service.
- A cryptographically random 32-byte `VST_LOCAL_TOKEN` was created and stored in the Windows user environment because no token existed. Never log or expose its value. Existing `ensure_windows_token.ps1` fails on Windows PowerShell/.NET because `RandomNumberGenerator.Fill` is unavailable; `pair_android_usb.ps1` also fails to parse due to encoding/accents. Fix and test both scripts.
- APK fails to remain launched. Android exit info reports native SIGABRT/status 6; logcat shows `FORTIFY: pthread_mutex_lock called on a destroyed mutex` in `hwuiTask0`/`hwuiTask1`, with stack in `libhwui.so`. Diagnose Kivy/SDL/HWUI compatibility on Android 16 and rebuild a new APK before retrying.
- End-to-end phone HTTP was not verified: Toybox has no `wget`, and the `nc` probe returned no response. Host-local health is confirmed; do not claim mobile connection complete.
- Full evidence and next steps: `docs/USB_SESSION_2026-10-10.md`. No trading engine started, no exchange calls/orders, no APK install, and no changes to PAPER/REAL persistent config.


## USB Android validation — 2026-10-10

- Redmi `2510DRA23E`, Android 16 / SDK 36, is connected and authorized over ADB. Installed package is `pt.andrevazao.vazaosovereigntrader` version 0.4.0 (versionCode 1024400).
- `adb reverse tcp:8765 tcp:8765` is active. PC `/health` returns HTTP 200 in PAPER mode.
- A temporary diagnostic API process is running on `127.0.0.1:8765` only, with PAPER auto-start disabled and REAL disabled in the in-memory config; the engine itself was not started. This is not a persistent service.
- A cryptographically random 32-byte `VST_LOCAL_TOKEN` was created and stored in the Windows user environment because no token existed. Never log or expose its value. Existing `ensure_windows_token.ps1` fails on Windows PowerShell/.NET because `RandomNumberGenerator.Fill` is unavailable; `pair_android_usb.ps1` also fails to parse due to encoding/accents. Fix and test both scripts.
- APK fails to remain launched. Android exit info reports native SIGABRT/status 6; logcat shows `FORTIFY: pthread_mutex_lock called on a destroyed mutex` in `hwuiTask0`/`hwuiTask1`, with stack in `libhwui.so`. Diagnose Kivy/SDL/HWUI compatibility on Android 16 and rebuild a new APK before retrying.
- End-to-end phone HTTP was not verified: Toybox has no `wget`, and the `nc` probe returned no response. Host-local health is confirmed; do not claim mobile connection complete.
- Full evidence and next steps: `docs/USB_SESSION_2026-10-10.md`. No trading engine started, no exchange calls/orders, no APK install, and no changes to PAPER/REAL persistent config.

## 2026-10-10 — Hot Path Lead/Lag hardening
- Hardened `PC_ENGINE/radar/hot_path.py`: normalized venue/symbol identity, rejects malformed prices/timestamps/latency and non-finite learned expectancy, and rejects negative local follower quote age instead of clamping it to zero.
- Added four regression tests in `tests/test_hot_path.py`.
- Focused suite: 29 passed; broader brain/learning suite: 61 passed in 18.91s.
- PAPER-only observation invariant preserved; no engine or live orders started.
- Android 16 Kivy/HWUI crash and PowerShell USB bootstrap script issues remain separate blockers.
- Detail: `docs/HOT_PATH_LEAD_LAG_HARDENING_2026-10-10.md`.

## Checkpoint 2026-10-11 — brain evidence integrity follow-up

- Product branch remains `hardening/require-client-order-id-at-real-boundary`; previous hot-path commit is `e8a98bf`, and this follow-up is being validated locally before commit. `artifacts/` remains untracked and must be preserved.
- `HotPathLeadLagEngine.set_expectancies()` now validates all incoming model rows before applying a single atomic update; invalid batches cannot partially mutate expectancy state.
- `HotPathOutcomeTracker` rejects malformed timestamps and non-finite/non-positive prices before resolving a pending PAPER outcome; exchange/symbol matching is normalized.
- Added five regressions across `tests/test_hot_path.py` and `tests/test_hot_path_outcomes.py`.
- Validation on PC: **65 passed in 7.85s** for the selected brain/learning suite; module `compileall` and `git diff --check` passed.
- No engine startup, exchange calls, orders, paid services/inference, or REAL changes. Android 16/Kivy/HWUI crash remains unresolved and separate.
- Next: inspect diff, commit this isolated increment, update persistent memory without staging the unrelated DGM-MAT modification, and assess safe PR publication strategy rather than pushing the branch blindly.


## Checkpoint 2026-10-11 — outcome registration integrity

- `HotPathOutcomeTracker.register()` now rejects non-finite/inconsistent opportunity evidence, invalid identity/direction, invalid timestamps/horizon/prices, and negative fee/slippage/latency costs before queueing.
- Net expectation must agree (within rounding tolerance) with expected response less all configured costs; identities are normalized on registration.
- Added regression coverage; selected brain/learning suite now **67 passed in 7.47s**, compilation and diff check passed.
- Safety invariant unchanged: observation-only/PAPER, no engine start, exchange calls, order submission, paid inference, or REAL-mode changes.


## Checkpoint 2026-10-11 — temporal consistency gate

- Outcome registration rejects follower-entry timestamps later than the leader timestamp and requires the supplied quote age to equal the timestamp difference. This prevents impossible chronology from polluting PAPER calibration.
- Validation after the change: 67 selected brain/learning tests passed in 7.45s; compile and diff checks passed. Commit `d0c0e02` is local; `artifacts/` remains untracked and preserved.


## Checkpoint 2026-10-11 — OOS freshness/cost diagnostics

- Completed PAPER outcomes now preserve follower quote age at signal, outcome receive latency, observed horizon deviation, and modeled total cost.
- Relationship-level chronological OOS reports expose additional-cost scenarios per relationship and group test outcomes into freshness buckets, with explicit legacy/missing-data coverage. Latency and horizon deviations are summarized when present.
- These fields are diagnostics only: stress costs are hypothetical deductions and never mutate source outcomes or authorize execution.
- Targeted tests: 38 passed in 3.92s; compilation and diff checks passed. Full suite validation and local commit remain pending.


## Checkpoint 2026-10-11 — market-regime OOS breakdown

- Relationship OOS test windows now report separate outcome statistics and additional-cost stress by recorded market regime, with per-regime sample sufficiency explicitly marked.
- This helps reveal a relationship whose aggregate result hides an adverse or under-sampled regime. Regime labels are only as trustworthy as the upstream labeling; unlabelled historical rows remain `UNCLASSIFIED`.
- Validation: 40 selected tests passed in 3.90s; module compilation and diff checks passed. Local commit pending. No execution authority is added.


## Checkpoint 2026-10-11 — multi-market research

- Research and source links recorded in `docs/MULTI_MARKET_EDGE_RESEARCH_2026-10-11.md`.
- Proposed order: read-only crypto spot CEX feeds first; then broker API/demo FX; later equities/ETFs and CEX-DEX. The strategy must distinguish directional lead/lag from two-leg arbitrage and use executable bid/ask/depth, fees, slippage, latency, partial fills, inventory, settlement/custody and regional eligibility.
- Official exchange APIs and provider permissions should precede UI automation. Android/desktop automation is a last-resort adapter, not a latency-critical data source. Capital ladder is a manual evidence/risk review gate, never automatic deposits.
- Validation after regime diagnostics: **78 selected brain tests passed in 8.52s**, compileall and git diff check passed. No exchange calls, orders, deposits, paid services or REAL-mode changes.

## Android LAN/Tailscale client checkpoint — 2026-10-20

- PR #388 remains the sole open PR for this work: https://github.com/AndreVazao/VazaoSovereignTrader/pull/388.
- Android now has separate local `lan_url` and `tailscale_url` settings. Legacy `pc_url` is migrated into the LAN field without guessing that it is a Tailscale address.
- GET requests may try LAN first and then Tailscale after a network-level failure; the last endpoint returning an HTTP response is remembered. HTTP 401/403 are not bypassed by trying another route. Non-GET requests and uploads are never automatically replayed.
- The `/health` probe is public and proves reachability only; the UI reports that authentication is not yet validated by this probe. Authenticated private-state probing remains follow-up work.
- GitHub Actions run 39419467665 / run #45 passed endpoint-selection unit tests and built/uploaded the debug APK. This does not prove the APK launches on a physical phone; Android 16 startup/logcat validation remains pending.
- Keep LAN/Tailscale addresses local to Android. Vercel must not proxy orders or LAN traffic; no public port-forward fallback. No exchange keys or trading execution logic were added.


## Checkpoint 2026-10-27 — cross-organization provenance audit

- PR #503 merged to `main` as `75fcc6d43c4207b18be830ac57a6a28021d2dd1a`; the exact pre-merge head had successful Python tests, PAPER smoke, Windows EXE workflow and reported security status.
- New branch: `work/cross-org-learning-provenance-2026-10-27`; PR #504 is open for a source-backed audit of shared-learning provenance.
- Audited `cloud/shared-learning/app/api/v1/artifacts/route.ts`, `lib/artifact.ts`, current migrations and `PC_ENGINE/core/vercel_shared_intelligence.py`.
- Confirmed: Supabase Auth protects artifact POST/GET; POST uses the authenticated user as owner and an allow-listed payload; GET exposes eligible, unexpired public aggregate payloads across users. The adapter omits local owner/device provenance.
- Gap: there is no verified organization/install/agent/department registry or end-to-end artifact provenance verification in the inspected migrations/API. Client-supplied IDs or display names must not be treated as identity proof.
- Audit document: `cloud/shared-learning/docs/CROSS_ORG_PROVENANCE_IMPLEMENTATION_AUDIT.md`. It defines the safe phased implementation: registry and membership, approved installation identity, signed provenance/lineage, client integration, and negative/expiry/revocation/outage tests.
- PR #504 checks were still pending at the last query; no merge performed. No production migrations applied, no cloud resources provisioned, no physical-device test, and no live trading side effects. Keep PAPER/read-only.


## 2026-10-27 — registry-backed provenance implementation checkpoint

- PR #503 is merged at `75fcc6d43c4207b18be830ac57a6a28021d2dd1a`.
- PR #504 remains open on `work/cross-org-learning-provenance-2026-10-27`; current work extends the earlier audit/scaffold with a registry migration, server-side provenance authorization and a separate verified-read endpoint.
- Added migration `cloud/shared-learning/supabase/migrations/202610270001_organization_scoped_provenance.sql` for organizations, memberships, installations/public keys, departments, agents and shared artifact provenance. It includes composite constraints to prevent cross-organization and mismatched agent/install/department references. Not applied to any live Supabase environment.
- Added `lib/verified-provenance.ts` to verify active organization membership/publishing role, active organization, approved installation, active agent/department scope, exact public payload digest and signature against the registry public key.
- `POST /api/v1/artifacts` now accepts an optional wrapper `{artifact, provenance}`. Legacy direct payloads remain accepted but explicitly return `legacy_unattributed`; wrapped payloads must verify. Provenance-backed artifacts are inserted ineligible and activated only after provenance persistence; conflicts are rejected.
- Added `GET /api/v1/artifacts/provenance`, which returns only verified, non-revoked provenance for active organizations, approved installations, active agents and eligible/unexpired artifacts, with minimal public labels/IDs. The legacy GET response remains unchanged for adapter compatibility.
- Added tests for provenance envelope integrity and registry-backed authorization in `tests/provenance.test.ts` and `tests/verified-provenance.test.ts`.
- Remaining blockers: enrollment/approval API, PC adapter signing and consuming provenance endpoint, database-transactional atomic persistence, migration/schema integration tests, and successful CI/deployment checks on the final PR head. Keep PAPER/read-only; do not claim production rollout.


- Follow-up on 2026-10-27: verified publication now calls service-role-only RPC `publish_verified_shared_learning_artifact` from `POST /api/v1/artifacts`. The SQL function rechecks membership/registry scope and atomically persists artifact + provenance, avoiding a public eligible artifact without its verified provenance. Still needs disposable-database integration/retry tests; not deployed.
- Added separate `GET /api/v1/artifacts/provenance` response for verified/non-revoked contributions, with minimal organization/installation/agent/department labels and IDs. Legacy `GET /api/v1/artifacts` remains unchanged.
- Latest changes are awaiting Vercel and Snyk status checks. No CI test run has been confirmed on the latest head; do not merge yet.


- 2026-10-27 digest hardening: public payload hashing now uses recursively key-sorted canonical JSON, the POST route uses the same digest helper, and the verified-provenance GET route rechecks the stored payload digest before returning contributor attribution. Added a test for property-order independence. Test execution and final preview checks are still pending.


- Additional release gate identified: TypeScript canonical JSON and Python `json.dumps(sort_keys=True)` do not guarantee identical float-number bytes. Before implementing adapter signing, define a cross-language canonicalization format (RFC 8785/JCS or schema-specific equivalent) and shared golden vectors. Do not enable signed publication before parity is proven.


## Checkpoint 2026-10-28 — JCS shared vectors extended (validation pending)

- PR #504 remains open and unmerged on `work/cross-org-learning-provenance-2026-10-27`.
- Shared canonical JSON fixture was extended with explicit negative-zero input (`-0.0` canonicalizes to `0`) and JSON control-character/quote escaping. The corrected fixture parses as valid JSON and is consumed by both the TypeScript and Python tests.
- The seven expected SHA-256 values were independently recalculated from the declared canonical UTF-8 strings and match the fixture. This is independent digest verification, not a substitute for running both implementations.
- Product branch head when this checkpoint was started: `ada068facdbc46e63fe89e96ab2198cb53e0a8fd`. The fixture commit itself has not yet been confirmed green by exact-head CI. Previous head `434f37e05721311b3ad4f9a01072403f7778ad03` had successful Python tests, Shared Learning Service (npm test, TypeScript check, build), Windows EXE/installer smoke and PAPER smoke.
- At the `ada068f...` check snapshot, Snyk was pending, Vercel reported a build rate-limit failure, and the workflow lookup had not returned exact-head runs. Do not claim exact-head validation or merge readiness until refreshed checks resolve.
- Python signing and production synchronization remain disabled. Continue PAPER/read-only.
- Next: confirm exact-head TypeScript/Python shared-vector and Ed25519 tests; resolve CI/Vercel/Snyk status; then continue the Python verified-provenance adapter, trusted enrollment/revocation/key rotation, disposable Supabase integration tests, cross-org visibility policy and local learning-memory persistence/concurrency tests.
- Persistent memory checkpoint recorded in `AndreVazao/andreos-memory`: `AndreOS/02_PROJETOS/VAZAO_SOVEREIGN_TRADER/CHECKPOINT_PR504_2026-10-28.md` (commit `626a2e1da1e239dd01b9d0234da6bcb17c775244`).



## Follow-up 2026-10-28 — numeric fixture token correction

- Current branch HEAD at this point: `59b7c93bdbb12aebd5969d1e90692456b1508de2`.
- Inspection found the shared JCS vector's `large` input had been stored as the integer token `100000000000000000000`. Python's standard JSON parser loads that token as an arbitrary-precision integer, which the `rfc8785` package correctly rejects outside the interoperable binary64 number domain.
- Corrected only the input token to `1e20`; the canonical output remains `100000000000000000000` under ECMAScript number serialization. JSON syntax was validated after editing.
- Independently recalculated SHA-256 for all seven declared canonical UTF-8 strings; all matched the expected fixture digests. This does not replace runtime tests.
- Exact HEAD actions are running: Python tests, Shared Learning Service tests/typecheck/build, and PAPER smoke were in progress; Windows EXE workflow was pending at last poll. Snyk pending; Vercel failed with a build-rate-limit indication.
- PR body refreshed to state the current HEAD and validation status. PR remains open, not merged.
- Next: obtain exact-head test outcomes; if all shared-vector tests pass, proceed to trusted enrollment/key lifecycle and disposable Supabase integration tests. Keep Python signing disabled and all activity PAPER/read-only.


## Follow-up 2026-10-28 — opt-in Python provenance signer and adapter

- Added `PC_ENGINE/core/shared_learning_provenance.py` with `VerifiedProvenanceSigner`: it accepts an injected Ed25519 private key in memory, canonicalizes the v1 provenance message through `PC_ENGINE/core/canonical_json.py`, computes the JCS payload digest, and emits a base64url signature.
- Added opt-in `VercelSharedIntelligenceProvider.push_verified(..., signer=...)`, which posts `{artifact, provenance}` to the existing `POST /api/v1/artifacts` contract. The legacy `push()` path remains unchanged for backward compatibility.
- Verified publishing requires `source_artifact_ids` to be explicitly present on each row (an explicit empty list declares a root); it never falls back to legacy unattributed publication and only counts success if the server returns both `accepted: true` and `provenance: "verified"`.
- Added tests for Ed25519 signing/verification, digest binding, public-field allow-listing, explicit lineage, and fail-closed handling of a legacy response.
- Product branch HEAD: `a67439eea7d0e9050a387e03ef18059cf4dc1212`. Exact-HEAD PAPER smoke passed and Snyk passed. Python tests and Shared Learning CI were queued/in progress at last poll; Windows EXE was pending. Vercel remained failed due to a build-rate-limit indication.
- This is an opt-in signing capability, not production activation. No trusted private-key provisioning, enrollment/approval, scheduler activation, production sync, or live trading is enabled. Do not activate it until current-head tests pass and the enrollment/key lifecycle and database/visibility gates are closed.
- Next: confirm the new Python tests and full CI on the current code, then implement explicit cross-organization visibility policy and disposable Supabase integration tests. Continue PAPER/read-only.


## Follow-up 2026-10-28 — explicit cross-organization visibility gate

- Added migration `202610280001_cross_org_visibility_policy.sql`. Existing/new organizations default to `organization_only`; only the explicit `cross_org_public` value permits cross-organization discovery. The migration does not change any organization to public.
- The verified provenance read endpoint now filters both contributor organizations and every lineage-source organization to active `cross_org_public` organizations, and applies a second fail-closed visibility check at response assembly.
- The legacy `GET /api/v1/artifacts` route now returns only rows owned by the authenticated user. It can no longer serve as an alternate cross-organization path that bypasses provenance/visibility checks.
- Added a unit test for the visibility policy helper: only the exact `cross_org_public` value is accepted; missing, null, organization-only, and unknown values fail closed.
- Product branch current work is on `work/cross-org-learning-provenance-2026-10-27`; PR #504 remains open and unmerged. New exact-HEAD CI must pass before claiming this change validated.
- Remaining: disposable Supabase integration tests for migration compatibility, RLS/grants, publication RPC atomicity and concurrent revocation; explicit trusted owner/admin workflow to change visibility; trusted installation/key lifecycle; local-memory persistence/concurrency/recovery tests. No production migration, cloud activation, orders, transfers, or live trading.


## Follow-up — serialize publication against registry revocation (2026-10-28)

- Hardened `publish_verified_shared_learning_artifact` so organization + publisher membership, installation, agent, and department authorization rows are locked with `FOR UPDATE` during the atomic publication transaction.
- This is intended to serialize a publication with concurrent membership suspension/revocation, installation revocation, or agent suspension rather than relying only on API-side preflight reads. The database migration and lock behavior are not yet validated against a disposable Supabase/Postgres instance; do not treat this as proven race elimination until concurrency tests run.
- CI was restarted by the latest source changes. Check results for the exact current PR HEAD; do not reuse green results from prior commits. Vercel remains blocked by the build-rate-limit error.


## Follow-up — exact-head CI and disposable DB schema smoke (2026-10-28)

- Confirmed exact-head workflows for commit `9bebf49442ff366785a0ca010eb44e9207ce235b`: Python tests, Shared Learning Service tests/typecheck/build, Trading Engine PAPER smoke, and Windows EXE workflow all completed successfully; Snyk is green.
- Vercel remains failed due to the explicit build-rate-limit response; this is an infrastructure gate, not a green check.
- Added `supabase/tests/verified_publication_schema_smoke.sql`, a read-only SQL assertion script for a disposable Supabase/Postgres database. It checks private-by-default visibility, allowed visibility values, RLS on required tables, RPC execute grants, the immutable-installation-key trigger, and direct-read restrictions. It has not yet been run against a real disposable database; do not claim database validation.
- New SQL test script advances the branch HEAD and triggers a new exact-head CI cycle. Await the result before claiming the latest branch is green.
- Next: execute the SQL smoke test against a disposable Supabase project, then add two-session tests for publication versus revocation and duplicate/conflicting publication. No production database changes or cloud activation.


## Follow-up — broadened disposable database schema smoke assertions (2026-10-28)

- Expanded `cloud/shared-learning/supabase/tests/verified_publication_schema_smoke.sql` to include RLS validation for `trader_departments` and direct-SELECT grant denial for anon/authenticated across the registry tables, provenance table, and shared artifacts table.
- This remains a read-only assertion harness for a disposable Supabase/Postgres database. It has not been executed against a database in this session; no syntax/runtime or database behavior is claimed as proven from the source review alone.
- Exact-head validation before this latest test-only commit: Python tests, Shared Learning tests/typecheck/build, PAPER smoke, Windows EXE and installer smoke, and Snyk all passed on `0df93d834840297abdf1662d04dd813859b799b0`. Vercel remains failed with a build-rate-limit indication. The new test-only commit requires its own exact-head CI verification.
- PR #504 remains open and unmerged. No production migration, cloud activation, orders, transfers, or live trading.


## Follow-up — transactional source-lineage gate (2026-10-28)

- Security review found that the signed `source_artifact_ids` list was being persisted without the publication RPC independently confirming that each source still existed and remained eligible. Added a transaction-level source check to `publish_verified_shared_learning_artifact`.
- The RPC now rejects non-string/empty/duplicate source IDs and checks each source for an eligible, unexpired artifact; verified, non-revoked provenance; an active organization explicitly marked `cross_org_public`; and approved installation/active agent/valid department identity. It locks the source artifact, provenance, organization and registry identity rows while publication runs to serialize against concurrent state changes.
- API maps `source_lineage_not_eligible` to HTTP 409. This is source-level hardening only until tested against disposable Supabase/Postgres with two-session race cases. PostgreSQL client tools are not available in the current working environment; no SQL execution is claimed.
- Product branch HEAD: `dcb86efd1cedcb15870f6c9b8dcc5d0be47f0125`. Current-head Python, Shared Learning, PAPER and Windows workflows are pending at last poll; Vercel has a build-rate-limit failure and Snyk is pending. Prior HEAD `49b19ce62c56a49b1244223f1cb2ec539f83c0cc` passed Python, Shared Learning, PAPER, Snyk and Vercel; Windows EXE passed while installer smoke was still in progress.
- PR #504 remains open/unmerged. No production migration, cloud activation, orders, transfers or live trading. Next: inspect current-head CI, run disposable database assertions and concurrency tests, and continue enrollment/key lifecycle and local memory recovery work.


## VST global checkpoint — 2026-11-20 (PR #578)

- Main is at merge commit `05d4e7c9123e29780d26b12b56fba3f20d5440e7`; PR #577 is merged. The active development line is PR #578, branch `feat/minimal-python-runtime-closure-2026-11-20`.
- PR #578 HEAD at this checkpoint: `22379427f8c81a5103d2e3379bd083196a4b9d50`. It remains open and Draft; no merge is authorized by CI status alone.
- Exact-HEAD GitHub Actions: Python tests, PAPER smoke, Linux Bubblewrap enforcement, Windows EXE and Windows installer all completed successfully. The Windows installer job completed previous-version install, upgrade, launch, health, uninstall and Learning Vault preservation smoke. CI does not replace physical PC validation.
- PR #578 adds explicit runtime-manifest validation, including recursive rejection of symlinks, special files, hard links and group/world-writable nested entries. The manifest is not yet consumed by the Bubblewrap builder.
- Critical blocker: the current Linux builder still mounts broad host roots such as `/usr`, `/lib` and `/bin` read-only. Host executables and files may remain visible. The manifest does not yet enforce runtime isolation, and it is not integrated with the worker supervisor, `IsolatedConnectorAdapter`, `ConnectorRegistry` or installer.
- Further blockers: TOCTOU-safe immutable runtime packaging and launch-time revalidation, negative Bubblewrap tests for undeclared host executables/files, provider-specific HTTPS egress policy, and Windows filesystem/network isolation.
- Keep third-party connectors disabled, Linux egress deny-all, and VST PAPER-only. Do not use exchange credentials, private accounts, LIVE trading or financial actions.
- Next engineering gate: make Bubblewrap consume a validated explicit manifest without broad host mounts; prove the declared interpreter starts and undeclared host tools/files are inaccessible; add adversarial lifecycle/path tests; then integrate the sandbox into worker supervision. Do not merge until security gates and all exact-HEAD CI checks pass.
- Current physical validation status: no local low-memory Windows PC, Linux installation, Android rotation/reconnect or LAN/Tailscale endurance test has been performed in this checkpoint.


## VST checkpoint — manifest-backed builder increment (2026-11-20)

- PR #578 remains the only active VST PR. It is open, Draft and not merged. Main remains `05d4e7c9123e29780d26b12b56fba3f20d5440e7`.
- The latest branch increment adds an opt-in `runtime_manifest` path to `build_linux_bwrap_command`. It revalidates the explicit manifest immediately before command construction, rejects mixing manifest and legacy roots, requires the command executable to match the manifest, creates only empty destination parents, creates private `/tmp` and `/work` before explicit mounts, and adds only declared read-only mounts. It suppresses legacy system mounts, loader-cache mounts, host certificate mounts and host PATH in this path.
- A real Bubblewrap integration test now compiles a minimal static probe and checks that `/usr/bin/id`, `/etc/passwd` and an undeclared host marker are inaccessible. The dedicated Linux workflow now installs GCC for this probe.
- Latest branch HEAD at this documentation update is tracked by PR #578. The last fully validated SHA remains `2a1875cf99798ca147bc3e4218e7b14f24524c63`; newer code has no confirmed exact-HEAD CI result yet.
- The manifest-backed builder is not integrated into `IsolatedConnectorAdapter`, worker supervision, `ConnectorRegistry` or installer. The legacy builder path still mounts broad host roots. Python runtime closure, TOCTOU-resistant immutable packaging, Windows filesystem/network isolation and provider-specific egress remain unresolved.
- Do not enable third-party connectors or claim production isolation. Keep Linux network deny-all and VST PAPER-only. No exchange credentials, private accounts, LIVE mode or financial actions.
