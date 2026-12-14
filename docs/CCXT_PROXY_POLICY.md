# VST public CCXT proxy policy

**Status — 14 December 2026**

CCXT clients intentionally do not inherit ambient HTTP_PROXY, HTTPS_PROXY, ALL_PROXY, or .netrc configuration. The CCXT requests session is kept at trust_env = false; blindly enabling it would import unrelated process-level proxy and authentication settings into every exchange connection.

For a deliberately configured public-data proxy, set **VST_CCXT_HTTPS_PROXY** to one http://host:port or https://host:port URL without embedded credentials. Optional proxy authentication is supplied separately through **VST_CCXT_HTTPS_PROXY_USERNAME** and **VST_CCXT_HTTPS_PROXY_PASSWORD**; both must be present. Credentials are percent-encoded only when constructing the in-memory requests proxy mapping and are never included in VST diagnostics. Ambient proxy variables remain ignored.

For a TLS-inspecting proxy with a private CA, set **VST_CCXT_CA_BUNDLE** to the absolute path of a readable PEM CA bundle. VST validates that the path resolves to a non-empty regular file and sets requests.Session.verify to that bundle. TLS verification remains enabled and is anchored to the explicitly supplied CA; VST never uses verify=false or CERT_NONE. Invalid proxy/CA configuration is rejected with a sanitized diagnostic; engine construction reports the affected venue as unavailable rather than aborting API startup.

If VST_CCXT_HTTPS_PROXY is absent, VST uses direct network egress. This explicit setting is the supported proxy configuration; ambient proxy variables are deliberately ignored. The setting affects public CCXT HTTP transport only and does not enable private account access, connector activation, LIVE mode, or order authority.
