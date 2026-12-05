# Provider discovery catalogue

The VST provider catalogue is open-ended. It is not limited to Binance, Coinbase, OKX, BingX or any fixed list.

## Current implementation

`PC_ENGINE/services/provider_discovery.py` enumerates the exchange IDs in the already-installed CCXT package and inspects each exchange's local `describe()` metadata. It records only known public market-data method declarations and sanitized HTTPS API origins. It does not call `load_markets`, make HTTP requests, authenticate, install packages, register adapters or execute provider API methods.

Discovery instantiates each already-installed CCXT exchange class and calls its local `describe()` method. This does execute trusted local CCXT metadata code; it does not call provider API methods, perform network I/O, authenticate or execute arbitrary third-party plugin packages. The output reports this distinction explicitly (`local_ccxt_metadata_code_invoked=true`, `provider_api_methods_called=false`, `third_party_plugin_code_executed=false`).

The output explicitly marks every candidate as `DISCOVERED_UNREVIEWED`, with `security_reviewed=false`, `owner_approved=false`, `registered=false` and `execution_allowed=false`. Emulated methods are distinguished from native support. Unknown methods are ignored rather than inferred.

A second metadata-only intake accepts owner-supplied documentation references for providers outside CCXT. It validates HTTPS URL syntax, rejects credentials, query strings, fragments, nonstandard ports and local/non-global addresses, and stores only the sanitized documentation origin/path. It does not fetch the page or establish that the domain belongs to the named provider. Such records remain `OWNER_SUPPLIED_UNVERIFIED`; domain ownership, official status, API semantics and security still require independent review.

This is discovery of the locally installed CCXT catalogue, not internet-wide crawling. Additional official provider directories and user-supplied documentation sources can be added as separate metadata-only discovery sources after their provenance and parsing rules are reviewed.

## Security boundary

- CCXT package code is already-installed trusted application dependency; this discovery function does not install or load arbitrary third-party adapter packages.
- No exchange credentials are accepted or read.
- API origins are reduced to HTTPS host origins; credentials, paths, query strings, non-HTTPS URLs, nonstandard ports, localhost and non-global IP addresses are discarded.
- DNS is not resolved and no connectivity claim is made. Actual egress must be enforced by the worker/OS sandbox, not by this metadata parser.
- Constructor/metadata exceptions are sanitized to exception type only.
- Candidate discovery never grants a connector runtime capability.

## Next stages

Official API documentation analysis, normalized capability mapping, adapter generation, dependency/provenance verification, isolated adversarial tests, signed security evidence, explicit owner approval and revocable activation remain separate gates. The public CCXT adapter exposes bounded ticker, OHLCV, order-book and trades reads, plus separate funding-rate and open-interest reads where the venue explicitly advertises native support. Each operation is checked independently against CCXT's `has` map; explicit `false` fails closed and emulated methods are not treated as native support. Funding/open-interest responses are normalized to finite numeric fields and raw exchange-specific `info` payloads are never returned.

The adapter rejects injected clients with non-empty credential fields (API key, secret, password, UID, token, private key, wallet/account identifiers). Reusing a Radar client is allowed only when it is demonstrably unauthenticated. These derivatives data reads are public observations only: they do not enable account access, leverage changes, orders or other mutations. This change does not alter PAPER mode.

## Adapter expansion in this branch

The existing public CCXT adapter also gains a bounded `trades` read:
- maximum 500 trades per request;
- normalized trade ID, timestamp, side, price, amount and cost;
- malformed/non-finite prices and invalid amounts are discarded;
- only CCXT's public `fetch_trades` method is called;
- a venue explicitly declaring `fetchTrades=false` is rejected;
- no raw CCXT response, private fields or exchange-specific `info` object is returned.

This does not enable private account methods, order creation/cancellation, transfers, withdrawals or derivatives operations. Native and emulated method declarations remain distinct in discovery metadata.
