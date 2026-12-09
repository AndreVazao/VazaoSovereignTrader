# Provider discovery and adapter lifecycle

**Status:** architecture contract; discovery is advisory and never grants execution permission.
**Security invariant:** an exchange/provider never receives access to VST strategy, Learning Vault, risk engine, credentials, or execution authority.

## Product scope

The provider catalogue is open-ended. Exchanges, brokers, market-data vendors, wallets, portfolio services, fintech providers and authorized web/desktop/mobile services may be discovered over time. Binance, Coinbase, OKX and BingX are examples, not an allow-list or product boundary.

## Lifecycle

1. **Discover** provider metadata from maintained public catalogues, CCXT's installed exchange catalogue, official provider directories, or an owner-supplied endpoint/documentation URL. Discovery is metadata-only; it must not submit credentials, create an authenticated client, or register an adapter.
2. **Inspect API** official documentation, API version, base domains, authentication model, public/private endpoint separation, data schemas, rate limits, WebSocket support, pagination, regional restrictions, terms, deprecation policy and incident/security notices. Record source URLs and retrieval timestamps.
3. **Map capabilities** into typed VST capabilities. Examples: `public_market_data.read`, `account_identity.read`, `account_permissions.read`, `balances.read`, `positions.read`, `orders.read`. Unknown or ambiguous capabilities are denied. Mutations such as `orders.create`, `orders.cancel`, `funds.transfer` and `funds.withdraw` remain disabled.
4. **Prepare adapter** behind the provider-neutral `ConnectorAdapter.read` contract. The adapter receives only a capability and bounded JSON request. It must not receive VST internals, strategy objects, Learning Vault handles, risk state, execution controls, or broad credential access.
5. **Verify supply chain**: pin package and dependency versions; record source commit/release, package hashes, signer identity and provenance; inspect dependency tree and license; reject mutable/unpinned artifacts and unexpected network destinations. A hash alone is not proof of publisher identity.
6. **Test in isolation** with deterministic fake endpoints first, then recorded fixtures, then explicitly approved public endpoints. Include malformed/oversized payloads, rate-limit responses, timeouts, DNS/redirect abuse, credential leakage, filesystem escape, child processes, crash cleanup and denial of undeclared capabilities.
7. **Security review** produces a signed evidence record: exact adapter/runtime hashes, test results, requested capabilities, network destinations, data classes, limitations, reviewer and expiry/revalidation date.
8. **Owner approval** is a separate, explicit grant for the exact provider, adapter hash, capability set and environment. Discovery, tests, provider verification or a green CI run never imply approval.
9. **Activate narrowly** only after the platform-specific OS sandbox, trust-root, immutable verification-to-execution identity, egress enforcement and revocation gates pass. Public-data access and private account access are separate grants.
10. **Monitor and revoke** on signature/hash drift, API changes, anomalous traffic, repeated failures, expired review or owner request. Revocation must prevent new launches and terminate active workers.

## Current implementation evidence

- `ConnectorManifest` and typed provider categories/access methods exist in `PC_ENGINE/core/platform_connectors.py`.
- `ConnectorRegistry` checks manifest capability, owner grant and provider verification; it applies request/response size bounds and per-provider rate limits.
- `CcxtPublicMarketDataAdapter` in `PC_ENGINE/exchanges/public_market_data.py` exposes bounded, unauthenticated public ticker, OHLCV, order-book and trades reads, plus funding-rate and open-interest reads only when the venue declares those methods as native support.
- `build_public_exchange_connector()` accepts any venue exposed by the installed CCXT package; this is broader than a fixed four-exchange list. It does not mean every venue has been reviewed or is production approved.
- Public responses are normalized to finite numeric fields and bounded collections; raw exchange-specific `info` payloads are not returned. Trades are limited to 500 records, order-book depth to 50 levels, and OHLCV history to 500 candles. Derivatives methods fail closed when support is absent, false, unknown or emulated.
- Injected CCXT clients are accepted only when credential state can be inspected and is empty. The guard checks common API/account credential names (including login aliases) case-insensitively through nested mappings and sequences, detects cycles, bounds traversal depth/size, and rejects unreadable, oversized or excessively nested configuration. Unknown non-string credential values are treated as present. This is a defensive client-state check, not a substitute for OS isolation or a separate public-only process.
- Existing runtime authorization is not a third-party code execution approval system. Production untrusted connector execution remains disabled.

- `verify_and_record_runtime_trust_bundle()` now verifies the detached Ed25519 root signature against the persisted POSIX protected generation/revocation state, rejects same-generation mutation unless the exact canonical bundle SHA-256 is already persisted, rejects rollback, and atomically records strictly higher generations together with the bundle digest. The protected-state v2 format reads legacy v1 state and upgrades it on the next monotonic write. It fails closed for missing/corrupt state and accepts a concurrent write only when the persisted generation, revocation set and bundle digest exactly match the verified candidate.
- This bridge records trust metadata only. It does not provision the root public key, initialize protected state, authorize a connector, bind a verified key to an executable artifact, or launch a worker. Root provisioning must remain independently administrator/OS controlled; Windows has no equivalent protected-state bridge yet.

- `PosixProtectedTrustStateStore.load_root_public_key()` now reads the fixed raw Ed25519 root-key file `runtime-root.ed25519` from the same administrator-owned 0700 directory. It requires exactly 32 bytes and reuses the protected reader's no-follow, regular-file, expected-owner, 0600-mode, single-hard-link, bounded/stable-read checks under the store lock. `verify_and_record_runtime_trust_bundle_from_protected_root()` derives the expected root key ID from those bytes and delegates to the existing signature/generation bridge.
- The root file is never generated, initialized, repaired or rotated by VST. An administrator/installer must provision it out of band. Missing or unsafe root material fails closed. The file-based loader is POSIX-only and is not hardware anti-rollback or a defense against root compromise.

## Capability expansion rules

Do not infer that a provider supports a capability merely because a similarly named method exists. Require all of:
- official API evidence and a documented schema;
- explicit provider manifest declaration;
- a narrow adapter method with bounded input/output;
- owner grant for the exact capability;
- provider verification and exact artifact identity;
- passing isolated negative and positive tests;
- OS-enforced destination policy and worker isolation.

A provider's API key, OAuth token or SDK must never be passed to discovery or documentation analysis. Private account onboarding, when separately released, begins with read-only scopes and a dedicated owner-controlled secret-entry/vault path; secrets never enter chat or third-party adapter metadata.

## Data catalogue and quality metadata

Every normalized observation should preserve provider ID, instrument/symbol, market type, capability, source timestamp, receive timestamp, sequence/update ID where supplied, schema/version, units, quote currency, endpoint/source reference, freshness, and quality flags. Missing values remain missing; never convert unavailable/stale data into zero or a healthy status. Cross-provider comparisons must account for symbol mapping, market type, quote currency, timestamp semantics, rate limits and regional product differences.

## Release gates

- Discovery produces candidates only; it cannot register or execute them.
- No automatic installation or execution of discovered code.
- No private credentials in discovery, test fixtures, logs, telemetry or CI.
- No broad filesystem, local-network or VST-service access from a provider worker.
- Network is deny-by-default; allow only reviewed provider HTTPS destinations with redirect, DNS rebinding, IP and peer-address checks enforced below the adapter layer.
- Linux and Windows each require independent OS-enforced filesystem and network negative tests.
- Trust state, signing/provenance, revocation and immutable launch identity must be integrated into the trusted supervisor.
- Explicit owner approval is required after the evidence report; approval is scoped and revocable.
- PAPER remains the only trading mode throughout this connector work. No orders, transfers, withdrawals or LIVE activation.
