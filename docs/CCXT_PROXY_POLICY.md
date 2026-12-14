# VST public CCXT proxy policy

**Status — 14 December 2026**

CCXT clients intentionally do not inherit ambient HTTP_PROXY, HTTPS_PROXY, ALL_PROXY, or .netrc configuration. The CCXT requests session is kept at trust_env = false; blindly enabling it would import unrelated process-level proxy and authentication settings into every exchange connection.

For a deliberately configured public-data proxy, set **VST_CCXT_HTTPS_PROXY** to one credential-free http://host:port or https://host:port URL. VST applies that explicit URL to the HTTP and HTTPS proxy mappings on the CCXT session while keeping trust_env = false. The setting is rejected if it contains embedded username/password, query parameters, a fragment, a missing hostname, or a non-HTTP(S) scheme.

TLS certificate verification for the exchange destination is not disabled or overridden. Do not add verify = false, ssl.CERT_NONE, credentials in the proxy URL, or credentials in ordinary proxy environment variables. Proxy authentication is not supported by this setting; use a local trusted forward proxy that does not require credentials in the URL.

If VST_CCXT_HTTPS_PROXY is absent, VST uses direct network egress. This explicit setting is the supported proxy configuration; ambient proxy variables are deliberately ignored. The setting affects public CCXT HTTP transport only and does not enable private account access, connector activation, LIVE mode, or order authority.
