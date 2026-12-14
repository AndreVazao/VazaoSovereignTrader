# PAPER collector diagnostics — 14 December 2026

## D1 — venue-isolated PAPER preflight

PAPER preflight now treats configured exchanges independently. A venue whose public ticker/rules check fails is reported in venue_health and as a warning when another configured venue is usable. If all configured exchanges fail, the engine performs a public Radar probe and may continue only when at least radar.min_healthy_venues (default 1) returns a usable observation. No usable venue remains fail-closed. REAL preflight retains strict all-error behavior. The fallback uses public tickers only; no private account or order capability is added.

## D2 — one shutdown deadline

engine.shutdown_timeout_seconds is the global shutdown join budget (default 8 seconds; accepted range 0.1–60 seconds). The engine signals all producer stop events before joining, then shares the remaining budget across the PAPER collector, shared-intelligence worker, engine loop and research worker. The collector's own configured timeout is an upper bound, not an additional wait. If the budget expires, diagnostics remain STOPPING, list live workers and expose elapsed time / budget_exhausted; no worker is force-killed and no durable store is closed while a producer remains active.

This is a bounded response-time contract, not a guarantee that every external request completes within the deadline. A request still in flight may outlive the deadline; the process must remain STOPPING until that worker exits.

## D4 — why a 5/15-second interval produced 90–120-second batches

The collector runs each cycle serially:
1. MarketRadar.snapshot() walks venues in order, and for each venue loads metadata (once) then requests every configured symbol sequentially.
2. The PAPER collector then requests OHLCV for every symbol sequentially.
3. Only after those operations and outcome processing does the loop wait for the remaining configured interval.

For N configured polling venues, M symbols and an 8-second per-request timeout, the first-cycle upper bound is approximately (N × M + N + M) × 8 seconds: N × M sequential ticker requests, up to N first-use metadata requests, and M sequential OHLCV requests. For example, N=6 and M=5 gives 328 seconds of request budget before the post-cycle delay. These are upper-bound sums, not expected timings; observed 90–120-second batches are consistent with only some requests reaching the timeout. interval_seconds=5 and adaptive effective_interval_seconds=15 are post-cycle delay targets, not guaranteed wall-clock sampling periods. A slow cycle is not evidence that the loop ignored the interval; the serial network work dominates it.

No concurrency increase is made blindly: parallel polling could multiply socket, memory and rate-limit pressure on the constrained Windows target. A future throughput change must use a bounded per-venue worker cap, preserve cancellation and CCXT rate limits, and be measured on the target PC.

## D5 — health source of truth

Authenticated /market-data-health now prefers the live engine.paper_collector.snapshot() when the engine-owned PAPER collector is running. It reports RUNNING, cycles, errors, active stage/symbol, shutdown state and public collection counters even when the standalone collector heartbeat file is absent. When the engine-owned collector is not running, the endpoint retains the standalone heartbeat-file behavior.

## D6 — proxy handling

See CCXT_PROXY_POLICY.md. The explicit VST_CCXT_HTTPS_PROXY setting is applied to the CCXT session without enabling ambient environment trust; TLS verification remains unchanged. No proxy credentials are accepted in the URL.


## E1/E2 — PAPER market-data degradation is not financial SAFE_MODE

The engine cycle now probes the independent public PAPER venue adapters and selects a healthy source instead of binding all symbol analysis to the first configured exchange. A failed Binance ticker request is recorded under unavailable venues; healthy BingX/Coinbase/OKX sources can continue PAPER analysis. Partial venue failure reports `RUNNING` plus `paper_market_data.state=DEGRADED` and an explicit `CONTINUE_PAPER_HOLD` policy. If no public venue is healthy, PAPER remains operationally held (`HOLD_NO_PUBLIC_DATA`) without setting the financial SAFE_MODE latch. REAL watchdog and preflight failures remain strict.

The financial safety latch is now persisted independently of runtime lifecycle. Stopping a latched engine reports `OFF` when every producer has exited, while `safe_mode_latched=true` continues to block start/resume until explicit recovery. Legacy recovery snapshots containing only `runtime_status=SAFE_MODE` remain fail-closed because their original cause cannot be safely inferred.

## E3/E4 — proxy transport and stop response

Proxy credentials are supplied through separate environment variables and never copied into diagnostics. A private CA bundle can be explicitly trusted through `VST_CCXT_CA_BUNDLE`; TLS verification remains enabled. Invalid transport configuration disables only the affected venue and records a sanitized diagnostic.

The authenticated `/stop` response now includes runtime status, shutdown state, elapsed time, configured budget, whether the budget was exhausted, active workers, and the preserved financial latch.
