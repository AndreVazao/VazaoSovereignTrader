# VST Product Readiness — 2026-12-04 checkpoint

**Verified main:** `efe779e075283e5cf1b5d4afde9d3b05eeb0cbe2`  
**Active implementation PR:** #612, HEAD `c8099b5b2750cf97e2323cf18762aa0e7e3f68a0`  
**Decision:** NOT COMPLETE. Continue PAPER/public-read-only engineering; no production third-party connectors and no physical-install acceptance claim.

## Exact-HEAD evidence

| Workflow | Run | Result |
|---|---:|---|
| Python | [47289593410](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/47289593410) | 1,821 passed, 5 skipped, 101 subtests passed |
| Connector sandbox Linux | [47289593424](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/47289593424) | 147 passed |
| Trading engine PAPER | [47289593413](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/47289593413) | Passed |
| Windows EXE + installer | [47289593576](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/47289593576) | EXE job passed; installer job still building the previous-version installer at checkpoint |

The Windows workflow is not fully green until both EXE and installer jobs complete. The preceding code HEAD `738f10a` passed all four workflows, but it does not include the filesystem-root ancestor and lock-name alias fixes and must not be used as evidence for HEAD `c8099b5`.

## Current implementation state

- POSIX trust-state storage now enforces the full directory path boundary, including `/`, with ancestor symlink/type/ownership/write-permission checks. State filenames ending in `.lock` are rejected to prevent state/lock inode aliasing. Strict file metadata, bounded canonical state, monotonic generation, append-only revocations, locking and atomic durable writes remain enforced.
- FIFO reads are non-blocking. Oversized encoded state is rejected before temporary-file creation.
- Four original CodeRabbit findings have been corrected and their inline threads resolved. The latest review found the missing `/` check and state/lock alias possibility; both are fixed with regression tests on HEAD `c8099b5`, and replies are posted. Reviewer resolution is pending. No independent human security approval exists.
- Windows trust-state backend remains unsupported. DPAPI alone is not anti-rollback.
- Production root provisioning/rotation, hardware-backed anti-rollback, immutable verified-to-executed runtime identity, supervisor/ConnectorRegistry integration, provider egress controls and independent Windows connector isolation remain blockers.
- Learning Vault has explicit backup/verify/restore primitives and tests. Full migration, crash-recovery, backup rotation/cadence and tenant-isolation drills remain incomplete.
- Public Market Data endurance and low-resource Windows acceptance remain pending. No physical target-PC validation is implied by GitHub CI.
- Android distribution/device acceptance, LAN/Tailscale discovery and pairing, and chronological out-of-sample research validation remain pending.

## Operating boundary

PAPER-only; public/read-only data. No private exchange credentials, LIVE mode, real orders, withdrawals or third-party connector activation. No direct main edits. Vercel previews are not code tests. Physical Windows acceptance remains separate from hosted CI.

---

# VST Product Readiness — 2026-12-02

**Repository:** AndreVazao/VazaoSovereignTrader  
**Current main:** `efe779e075283e5cf1b5d4afde9d3b05eeb0cbe2`  
**Latest code-bearing commit:** `8f89fe256bbb84f4d08bd94ec22534b390db8a36`  
**Decision:** NOT COMPLETE. Suitable only for continued PAPER/public-read-only engineering; no production third-party connectors and no physical-install acceptance claim.

## Evidence by exact commit

| Commit / workflow | Evidence | Interpretation |
|---|---|---|
| `8f89fe25` Python, run 46825007573 | 1,796 passed; 5 skipped; 101 subtests | Code-bearing SHA validated |
| `8f89fe25` PAPER, run 46825007612 | 82 passed | PAPER safety/lifecycle validated |
| `8f89fe25` Windows, run 46825007639 | EXE and installer passed | Install/upgrade/health/uninstall lifecycle CI |
| `efe779e0` Linux sandbox, run 46885375896 | 122 passed | Applicable Linux workflow on current docs-only main |
| `efe779e0` Python / PAPER / Windows | Not triggered by path filters | No conclusion for these workflows on this SHA |
| Vercel | Informational | Not code validation |

Windows artifacts for `8f89fe25`: [portable ZIP](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46825007639/artifacts/15576817567), 65,850,607 bytes; [installer ZIP](https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/46825007639/artifacts/15578255421), 283,416,211 bytes. CI artifacts are not formal releases and do not prove physical PC acceptance.

## Readiness matrix

| Area | State | Remaining acceptance |
|---|---|---|
| Headless backend / Windows EXE | CI validated | Physical target-PC install and endurance |
| PAPER lifecycle and risk gates | Automated tests pass | Physical low-memory endurance; no LIVE |
| Compact / Performance resources | Automated limits and sampling tests | Measure actual RAM/CPU on target PC |
| Public Market Radar | Implemented | Long-duration freshness, reconnect and data-gap tests |
| Market-data quality | Partially validated | Sustained stream quality and provenance |
| Learning Vault integrity | Hardened; CI passes | Full backup/restore, migration and crash recovery |
| Connector security | NOT production-ready | Trust root, monotonic state, immutable runtime, launch integration, egress and Windows isolation |
| Local authentication | Automated token / DPAPI tests | Physical installation and recovery |
| Windows installer | Install/upgrade/uninstall CI passes | Physical Windows 10 acceptance |
| Linux | Bubblewrap sandbox CI passes | Reproducible complete product package and lifecycle |
| Android | Code/workflows exist | Signed APK distribution and physical device acceptance |
| LAN / Tailscale | Partial routing implementation | Discovery, pairing, approval and reconnect |
| Research / OOS | Pipeline exists | Reproducible chronological OOS with fees, slippage and execution costs |
| Organization isolation | Architecture only / partial | Enforced tenant boundaries and adversarial tests |
| Governance / release | Incomplete | Branch protection, rulesets, formal release and signed artifacts |

## Highest-priority blockers

### 1. Connector execution security — hard deny

Merged PR #607 is foundational sandbox work, not production activation. The trust bundle verifier accepts a caller-supplied root public key, expected key ID, minimum generation and prior revocations. That is intentionally a verification primitive, not a protected trust store. The system still lacks:
- independently provisioned root public key and authenticated root rotation;
- administrator/OS-protected monotonic generation and revocation state;
- immutable content-addressed runtime installation or descriptor-backed execution identity;
- supervisor and ConnectorRegistry integration with no legacy or unsigned fallback;
- provider-specific OS-enforced HTTPS egress and DNS/redirect/rebinding defenses;
- independent Windows filesystem and network isolation;
- adversarial tests proving the exact verified object is the object executed.

No production private signing key may enter source, CI or user installation. Tests use ephemeral keys only. Public first-party market-data collection remains separate. Third-party connectors remain disabled.

### 2. Learning Vault recovery

PR #608 prevents destructive replacement of corrupt manifests and bounds concurrent reads. It does not by itself prove end-to-end backup/restore, cross-version migration, crash recovery, backup rotation, tenant isolation or physical recovery. Build and test these as separate explicit operations; never silently migrate or delete user records.

### 3. Physical low-resource Windows acceptance

Issue [#560](https://github.com/AndreVazao/VazaoSovereignTrader/issues/560) remains open. On the actual Windows 10 machine (approximately 3 GB RAM), record idle/peak RAM, CPU, disk growth, public feed freshness, reconnect behavior, worker shutdown deadline and recovery after forced network loss. GitHub-hosted CI is not a substitute.

### 4. Governance and release

Issue [#605](https://github.com/AndreVazao/VazaoSovereignTrader/issues/605) remains open. Current main is not protected and no rulesets are configured. Formal GitHub Releases are absent; `mobile-v0.4.1` is an old tag. Do not claim enforced review or release provenance until configured and verified.

## Next engineering sequence

1. Build a protected trust-state design and implementation with explicit platform backends; fail closed if the OS-protected root/counter is unavailable. Test atomic updates, crash consistency, rollback, revocation monotonicity and concurrent writers.
2. Build immutable content-addressed package staging and promotion. Verify package digest and ownership at the exact launch boundary; test rename/replacement races. Do not integrate registry until the same verified object is guaranteed to execute.
3. Integrate Linux manifest-backed Bubblewrap through a dedicated supervisor lifecycle only after trust and immutable-runtime gates pass. No broad-system or unsigned fallback.
4. Implement Windows OS-level filesystem/network isolation independently; do not map Linux claims onto Windows.
5. Complete Vault backup/restore and migration drills with byte-for-byte evidence preservation.
6. Run physical Windows low-memory acceptance when the PC is available.
7. Complete OOS research, platform packaging, LAN/Tailscale discovery and formal release governance.

## Operating boundary

PAPER-only; public/read-only data. No private exchange credentials, real orders, LIVE mode, withdrawals or third-party connector activation. No direct main edits. Use isolated branches and reviewable PRs. Exact-head applicable CI is required; path-filtered workflows that did not run are recorded as not triggered, never as passed.


## Provider discovery and adapter lifecycle — 2026-12-04

The VST product scope is provider-neutral and open-ended; the four commonly named exchanges are examples, not a closed list. The installed CCXT catalogue can supply candidate exchange IDs, and the existing public adapter can build credential-free public ticker, OHLCV and order-book connectors for supported venues. Candidate discovery is not approval and does not imply every exchange's API has been reviewed.

Current adapter data coverage is limited to:
- Ticker: source timestamp, last, bid, ask, high, low, base volume and quote volume.
- OHLCV: bounded candles with timestamp, open, high, low, close and volume.
- Order book: source timestamp, bounded bids and asks.

Not currently exposed by this adapter: public trades, funding rates, open interest, liquidations, options/derivatives metadata and private account information. These require explicit capability mapping, endpoint/schema review and new tests before exposure.

The new provider discovery and adapter lifecycle contract defines metadata-only discovery, API inspection, capability mapping, adapter preparation, supply-chain verification, isolated adversarial tests, signed security evidence, explicit owner approval, scoped activation and revocation. No connector may access VST strategy, Learning Vault, risk engine, credentials or execution authority.

## Windows workflow final status

The earlier checkpoint's pending status is superseded. On exact PR #612 HEAD c8099b5b2750cf97e2323cf18762aa0e7e3f68a0, Windows run https://github.com/AndreVazao/VazaoSovereignTrader/actions/runs/47289593576 completed with both build-exe and build-installer successful. The installer completed previous-version install, upgrade, launch, health, uninstall and Learning Vault preservation. Exact-head Python, Linux sandbox and PAPER runs are also green as recorded above. This remains hosted CI, not physical PC acceptance.
