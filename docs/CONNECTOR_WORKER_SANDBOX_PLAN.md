# Current security checkpoint — 2026-12-04

Current implementation PR: [#612](https://github.com/AndreVazao/VazaoSovereignTrader/pull/612), HEAD `738f10a212767f4f89ab39240bd3c04268a17190`.

The POSIX protected trust-state primitive now validates the complete absolute directory path before touching state: every component is inspected with `lstat`; symlink and non-directory components are rejected; ancestors must be administrator-owned (or root-owned) and must not be group/world writable unless they are root-owned sticky directories. Relative paths and `..` traversal are rejected. The final state directory remains exactly mode `0700`; state and lock files remain exactly mode `0600`, regular, single-link and non-symlink.

State reads are bounded and non-blocking for special-file rejection. Encoded updates above 64 KiB fail before temporary-file creation. Generation must increase strictly and revocations cannot be removed through the normal update API. Atomic replacement and fsync behavior remain fail-closed.

Exact-HEAD CI on `738f10a`: Python 1,819 passed / 5 skipped / 101 subtests; Linux Bubblewrap 145 passed; PAPER passed; Windows EXE build/smoke passed while the installer job was still in progress at the checkpoint. These are hosted CI results only.

**This primitive is not production connector activation.** It is not a hardware/TPM anti-rollback counter; a privileged/root attacker can roll back local disk state. Windows trust-state protection is unsupported. Production trust-root provisioning and rotation, immutable verification-to-execution identity, ConnectorRegistry/supervisor integration, provider egress enforcement and Windows filesystem/network isolation remain mandatory gates. Third-party connectors must remain disabled.

---

**Current status (2026-12-02 12:56 UTC):** `main` is `efe779e075283e5cf1b5d4afde9d3b05eeb0cbe2`. The latest code-bearing main commit is `8f89fe256bbb84f4d08bd94ec22534b390db8a36` (PR #608). PRs #607 (sandbox groundwork), #608 (Learning Vault integrity) and #609 (documentation) are integrated; there are currently no open PRs. Exact code-SHA evidence: Python run 46825007573 (1,796 passed, 5 skipped, 101 subtests), PAPER run 46825007612 (82 passed), Windows EXE and installer run 46825007639 passed. Installer smoke included previous-version installation, in-place upgrade, engine health, supervisor lifecycle and degraded recovery, fail-closed uninstall, successful uninstall and Vault SHA-256 preservation. On current documentation-only main SHA, Linux sandbox run 46885375896 passed 122 tests; Python, PAPER and Windows were not triggered by their path filters. The unassociated branch `docs/refresh-sandbox-readiness-2026-12-02` is 4 ahead / 1 behind and must not be reused without reconciliation.

The production supervisor/ConnectorRegistry still does not launch third-party workers through the manifest-backed Bubblewrap path. The Ed25519 runtime-inventory and trust-bundle modules are prototypes, not a production trust store, signer, installer integration or launch gate. There is no protected root provisioning, monotonic anti-rollback persistence, immutable verification-to-execution identity, provider-specific egress or Windows filesystem/network isolation. Keep third-party connector execution disabled. Target-PC Windows 10 / approximately 3 GB RAM acceptance remains open under issue #560; the Linux sandbox CI is not physical product acceptance.

**Last reviewed:** 2026-12-02 12:56 UTC

**Current status (2026-12-02):** `main` is `c363ce3fbce533dc7dc33ce93506d094085e858b`; the latest code-bearing main commit is `8f89fe256bbb84f4d08bd94ec22534b390db8a36` (PR #608), with PR #609 adding documentation-only changes afterward. PR #607 was merged at `97e008fa663777b7dd62da1102f0505b94224680` from exact HEAD `190e181c1168fe5153f7deb2a5f269663ca1c7ce`; its exact-head Python, PAPER, Linux Bubblewrap, Windows EXE and installer checks passed. The merge SHA passed Python, PAPER and Linux checks; its Windows push run was cancelled by workflow concurrency, then the subsequent PR #608 merge SHA `8f89fe256bbb84f4d08bd94ec22534b390db8a36` passed Python (1,796 passed, 5 skipped, 101 subtests), PAPER (82 passed), and both Windows EXE/installer jobs. The Linux sandbox workflow did not rerun on `8f89fe` because PR #608 changed only `PC_ENGINE/core/data_vault.py` and `tests/test_data_vault.py`; the sandbox code was unchanged from the tested `97e008` SHA. The Windows installer smoke on `8f89fe` exercised silent install, in-place upgrade, engine health, installed market-data supervisor start/stop/restart/degraded recovery, fail-closed uninstall and Learning Vault SHA-256 preservation. PR #609 (`c363ce3`) only changed CI-policy and Windows Vault documentation; its paths do not trigger code workflows. The production supervisor/ConnectorRegistry still does not launch third-party workers through the manifest-backed Bubblewrap path. PR #607's Ed25519 runtime-inventory implementation remains a prototype, not a production trust store, signer, installer integration or launch gate. Production trust-bundle provisioning/rotation, TOCTOU-resistant launch, provider-specific egress and Windows filesystem/network isolation remain blockers. Keep third-party connector execution disabled.
**Last reviewed:** 2026-12-02
**Historical base:** `05d4e7c9123e29780d26b12b56fba3f20d5440e7` (PR #577 merge commit; includes PR #576; not the current main SHA)

## Current enforced worker controls on main

The one-shot worker currently provides:
- POSIX `RLIMIT_AS` and `RLIMIT_CPU`, preserving stricter inherited soft and hard limits.
- Windows Job Object per-process memory and CPU-time limits with kill-on-close.
- Dedicated POSIX process group / Windows Job Object process-tree cleanup.
- Credential-shaped environment variable removal before adapter factory execution.
- Bounded JSON IPC and sanitized errors.

These controls do not isolate filesystem access or restrict network egress. The worker remains disconnected from the live connector registry. Do not execute untrusted third-party adapters.

## Implementation merged in PR #607

`PC_ENGINE/core/connector_runtime_manifest.py` now validates an explicit runtime closure:
- Requires an absolute, existing, non-symlinked executable and explicit regular-file/directory entries.
- Rejects executable, file, alias-source and directory paths that overlap host-owned sensitive/system roots, including nested descendants and ancestor mounts; package runtime sources must not come from user, VST state, host configuration, scratch or broad system trees.
- Rejects broad or sensitive directory roots, duplicates, type conflicts, symlinks, missing paths and overlapping mounts.
- Rejects hard-linked runtime files and group/world-writable runtime files or directories, reducing alias-based mutation and untrusted-owner replacement risks.
- Recursively rejects symlinks, special files, hard-linked files and group/world-writable nested files/directories inside every exposed runtime directory; TOCTOU protection still requires immutable packaged roots and revalidation immediately before mounting.
- Rejects files or the executable hidden beneath a separately declared directory mount; the directory mount itself is the sole exposure declaration for its contents.
- Does not run `ldd`, execute discovery tools, infer dependencies or widen mounts.
- Produces immutable mount records and exposes `revalidate_runtime_manifest()` to reconstruct and re-inspect every declared source immediately before command construction.

`PC_ENGINE/core/connector_worker_sandbox.py` now supports two deliberately separate paths:
- Uses separate user, PID, IPC, UTS and network namespaces; host network access is denied.
- Clears the inherited environment and sets only a minimal PATH, HOME and TMPDIR.
- Legacy compatibility path: mounts selected broad system/runtime roots read-only, masks `/usr/local`, and sets PATH to `/usr/bin`. This path is not a minimal runtime and remains unsuitable for untrusted third-party connectors.
- Manifest-backed path: rejects simultaneous legacy `runtime_roots`, revalidates the manifest, requires `command[0]` to match the declared executable, creates only empty destination parents, mounts only explicit manifest entries read-only, sets PATH to `/work/bin`, and does not mount `/usr`, `/lib`, `/bin`, `/etc/ld.so.cache` or the host certificate tree. Private `/tmp` and `/work` tmpfs mounts are created before explicit mounts so declared destinations beneath those parents are not shadowed.
- Does not mount the host root, home, VST data, Learning Vault, credentials or host temporary directory.
- Uses private `/tmp` and `/work` tmpfs mounts with explicit size limits (16 MiB and 64 MiB by default; each is capped at 256 MiB).
- Canonicalizes the executable path and rejects broad/sensitive runtime roots, undeclared executable paths, invalid tmpfs sizes and missing/non-executable Bubblewrap.
- Fails closed on unsupported platforms or setup errors.

A dedicated Linux GitHub Actions workflow installs Bubblewrap and GCC and runs real sandbox execution tests. The legacy-path test attempts to read a host-only file, connect to a host loopback listener, verify inherited environment variables are cleared, verify normalized HOME/TMPDIR values, and inspect both private `/tmp` and `/work` tmpfs capacities. A manifest-backed static probe checks that `/usr/bin/id`, `/etc/passwd` and an undeclared host marker are inaccessible while the explicitly mounted static executable runs. Both integration tests must execute, not silently skip, in that workflow.

**Source-path confinement (2026-11-21):** the manifest validator now rejects any source path that is inside, or is an ancestor of, a host-owned sensitive/system root. This applies to the interpreter, ordinary files, alias sources and directory mounts; it closes the gap where a nested path such as a user-home subdirectory or host configuration subtree could otherwise pass the exact-root checks. Tests cover nested file/directory/executable/alias sources and a parent directory that would contain the sensitive root. The test suite substitutes a synthetic sensitive root so it remains portable across CI runners.

**Additional manifest hardening (2026-11-20):** regular runtime files must have a single hard link and must not be group/world writable; runtime directories must not be group/world writable. Focused tests cover each rejection. This narrows alias and permission risks but does not eliminate privileged-owner replacement or TOCTOU races; the packager must still provide immutable runtime roots and production launch must revalidate immediately before mounting.

**Security blocker — broad runtime exposure (2026-11-20):** the builder still mounts broad read-only `/usr`, `/lib`, `/bin` and related roots, so host tools and binaries can remain visible/callable. Masking `/usr/local` does not make this a minimal runtime. The manifest validator is groundwork only: until `build_linux_bwrap_command` consumes a validated manifest and mounts only its explicit entries, this blocker remains open. The next implementation step is to make manifest-backed mounting the only accepted execution path, create only the required empty destination parents, reject any undeclared executable or dependency, and add real Bubblewrap tests proving host executables and unrelated host files are absent. Do not enable connector execution in the meantime.

**Important limitations:** this remains a command builder plus an isolated execution test. It is not yet called by `IsolatedConnectorAdapter`, does not provision or clean a production worker lifecycle, and does not provide provider-specific HTTPS egress. Windows filesystem/network sandboxing is not implemented. Do not describe this branch as a complete sandbox.

## Required security contract

The worker may be enabled for an adapter only when every required control is positively verified. Missing platform support, policy ambiguity, setup failure, or enforcement-test failure must deny execution.

### Filesystem
- Use a fresh per-invocation writable area with an enforced size limit.
- Do not expose the VST data directory, configuration, Learning Vault, user home, SSH material, browser profiles or application secrets.
- Mount only explicitly declared, reviewed runtime roots read-only.
- Enforce the boundary in the operating system, not only through Python path checks or changing the current directory.
- Keep writable scratch ephemeral and bounded; return only bounded, sanitized output through worker IPC.
- Test traversal, symlink/reparse-point escapes, hard links, inherited handles, temporary-directory discovery and child-process access.
- Treat path validation followed by a later mount as a potential time-of-check/time-of-use boundary; production integration must keep runtime roots immutable for the launch or use an fd-based launch design.

### Network egress
- Deny by default. The current Bubblewrap prototype denies all network; provider-specific allowlisting is not implemented.
- Future providers may reach only explicitly approved HTTPS destinations and required DNS resolution.
- Resolve and validate every destination; reject loopback, link-local, private, multicast, unspecified, reserved and cloud metadata addresses unless a narrowly documented exception is approved.
- Prevent DNS rebinding and redirect-based policy escape; validate the connected peer address, not only the original hostname.
- Block arbitrary ports, raw sockets, local-network scanning, proxy inheritance and access to local VST services.
- Apply policy below the Python adapter layer (OS firewall/network namespace/AppContainer or equivalent). URL validation and monkey-patching sockets are not enforcement.
- Treat redirects, alternate IP literals, IPv4-mapped IPv6, IDNA names, CNAME chains, proxy variables and connection reuse as explicit test cases.

### Platform enforcement
- Linux: the legacy Bubblewrap path has real CI coverage for host-file denial, host-loopback denial, inherited-environment removal, normalized HOME/TMPDIR and bounded tmpfs. The opt-in manifest-backed builder has command-construction and source-revalidation tests plus a real static executable probe; CI passed on PR #578 HEAD `27051f98bc0a1992300db6f1cb8b1e2dc730d02e`, confirming undeclared `/usr/bin/id`, `/etc/passwd` and a host marker are inaccessible. This is not yet a packaged Python runtime closure. Still required: packaged Python closure execution, worker lifecycle integration, adversarial path/child-process tests, bounded cleanup, restricted syscalls/capabilities and reviewed provider egress policy. The broad `/usr` mount remains a blocker in the legacy path; the manifest-backed path must be the only path permitted for untrusted workers.
- Windows: implement AppContainer/restricted token plus Job Object, explicit capability policy, private scratch ACLs and Windows Firewall/WFP enforcement. Job Objects alone do not provide filesystem or network isolation.
- Do not claim platform parity until both platforms have independent negative tests proving that denied file and network access actually fails.

## Integration gates

1. Require the dedicated Linux Bubblewrap workflow to pass on the exact PR HEAD.
2. Extend Linux negative tests for path traversal, symlink escapes, child processes, cleanup, crash, timeout and policy reload.
3. Implement the equivalent Windows OS boundary or keep Windows adapter execution disabled.
4. Verify the worker cannot read VST configuration, Vault files, user secrets or local service endpoints.
5. Define provider-specific egress allowlists and prove redirects, DNS rebinding and private-address escapes are blocked before enabling any network access.
6. Integrate the sandbox into the worker supervisor only after all applicable platform gates pass.
7. Keep the worker disconnected from `ConnectorRegistry` until the integration gates pass.
8. Enable only first-party, public, read-only providers initially; no credentials, private account scopes, trading, transfers or withdrawals.

## Explicit non-goals

- No account linking or credential forwarding.
- No private exchange APIs.
- No LIVE mode or financial execution.
- No cloud sandbox provisioning or paid service activation.
- No claim of physical Windows/Linux validation from CI alone.

## Acceptance evidence

The eventual integration PR must include:
- A platform-by-platform enforcement matrix with exact OS APIs/features.
- Negative tests demonstrating denied file reads, denied network access and bounded writable storage.
- Exact-head Python, PAPER, Linux and Windows workflow results.
- Sanitized diagnostics proving setup failures fail closed.
- Documentation distinguishing implemented controls from deferred controls.

Until all gates pass, the worker is resource-limited and the Linux sandbox command builder is a prototype; neither is a complete production security sandbox.

## Exact-HEAD verification checkpoint — 2026-11-22

Verified against PR #578 HEAD `e5c0e9fefbc6a69b3c91a9fce0e519aefd31fdc0` (branch `feat/minimal-python-runtime-closure-2026-11-20`). All four applicable workflows completed successfully on this exact SHA:

- Python tests: run `44904591206`, job `test` — success.
- PAPER lifecycle and safety: run `44904591234`, job `PAPER lifecycle and safety boundaries` — success.
- Connector sandbox Linux: run `44904591241`, job `linux-bubblewrap-enforcement` — success.
- Windows EXE/installer: run `44904591213`; both `build-exe` and `build-installer` — success. The installer job completed previous-version installer build, upgrade installer build, install/upgrade/launch/health/uninstall and Learning Vault preservation smoke test, and artifact upload.

The Windows lifecycle is therefore no longer pending on this SHA. This is CI evidence, not physical PC validation.

The Linux job still proves the manifest-backed static executable probe and sandbox boundaries; it does **not** prove a packaged CPython runtime. The runtime package, real interpreter imports, bounded worker IPC, parent-side sandbox launcher/supervision, authenticated immutable manifest, TOCTOU closure, provider egress and Windows filesystem/network sandbox remain unimplemented gates. The existing `IsolatedConnectorAdapter` still starts a multiprocessing worker directly; do not route untrusted adapters through it or enable third-party connectors.

PR #578 remains Draft. Do not merge on green CI alone. The next implementation increment must be a reproducible, pinned Linux CPython runtime package with a complete explicit dependency closure and a real Bubblewrap test that starts that interpreter, imports the worker bootstrap and declared extensions, handles one bounded IPC request, and verifies host files/network remain inaccessible. If the runtime cannot be packaged without broad host mounts or unauthenticated mutable paths, fail the build rather than weakening the manifest policy.

## Signed runtime inventory prototype (2026-11-29)

A separate Ed25519 attestation primitive now exists in
`PC_ENGINE/core/connector_runtime_attestation.py`, with adversarial unit
coverage in `tests/test_connector_runtime_attestation.py`. It builds a
deterministic inventory of every directory and regular file below a runtime
root, records relative paths, file sizes, permission modes and SHA-256 content
digests, then signs the RFC 8785 canonical inventory bytes with Ed25519.

Verification requires a public key supplied by an external pinned trust store.
The signer and verifier now validate the inventory document structure before
cryptographic use: exact field sets, normalized unique paths, deterministic
entry ordering, valid file digests/modes/sizes, executable membership and
aggregate size bounds. The verifier also rejects unknown or revoked key IDs,
invalid signatures, duplicate JSON keys, symlinks, hard links, special files,
writable entries, missing or additional files, content changes and permission
drift. Inventory discovery is
bounded to 100,000 total entries and 2 GiB of aggregate regular-file content;
these limits are enforced while enumerating, before unbounded hashing can occur. The private signing key
is not generated, persisted or shipped by the runtime module; it remains an
offline release-authority responsibility.

The primitive is not yet connected to package production, the protected
manifest validator, the Linux launcher or ConnectorRegistry. It also does not
by itself close filesystem TOCTOU races or provide a production key-rotation
and revocation distribution service. The runtime package must remain root-owned
and immutable to the worker identity, and untrusted third-party connectors
remain disabled until verification is enforced at the production launch
boundary on each supported platform.

The Linux sandbox CI workflow now includes the attestation tests. Exact-head
CI results are required before treating this prototype as validated. The latest resource-limit and document-schema hardening adds regression tests
for global entry counting, aggregate byte limits, malformed field sets,
noncanonical ordering and invalid signed documents. These changes are not
considered validated until all required workflows pass on the resulting PR HEAD.


## Exact-HEAD verification checkpoint — 2026-11-29 22:49 UTC

Verified PR #607 HEAD `f9e6b71c453d1019a1c859a7554df33408c05d37` against base `ac4709b9eda911fbbe8c9a54b12f1a06759bffd8`. All required workflows completed successfully on this exact HEAD:

- [Python suite — run 46318811038](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46318811038): **PASS**.
- [Linux Bubblewrap enforcement — run 46318811036](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46318811036): **PASS**.
- [PAPER lifecycle and safety — run 46318811058](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46318811058): **PASS**.
- [Windows EXE and installer — run 46318811035](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46318811035): **PASS** for both jobs. The installer smoke test completed install, upgrade, launch, health, uninstall and Learning Vault preservation; EXE and installer artifacts were uploaded.

This confirms CI only. It does not establish physical Windows acceptance or close the sandbox TOCTOU, production trust-store, provider egress, Windows filesystem/network isolation or supervisor/ConnectorRegistry integration gates. PR #607 remains Draft; third-party connectors remain disabled.


## Exact-HEAD verification checkpoint — 2026-11-30 04:43 UTC

Verified PR #607 HEAD `ae26dffb603e2a22c60bbd3d009a303b53c347cc` against base `ac4709b9eda911fbbe8c9a54b12f1a06759bffd8`. All applicable workflows completed successfully on this exact HEAD:

- Python suite — run `46320417968`: **PASS**.
- Linux Bubblewrap enforcement — run `46320417901`: **PASS**.
- PAPER lifecycle and safety — run `46320417963`: **PASS**.
- Windows EXE and installer — run `46320417982`: **PASS** for both jobs.

This confirms CI only. It does not establish physical Windows acceptance or close sandbox TOCTOU, production trust-store, provider egress, Windows filesystem/network isolation or supervisor/ConnectorRegistry integration gates. PR #607 remains Draft; third-party connectors remain disabled.
