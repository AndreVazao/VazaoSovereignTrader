# Signed connector runtime launch binding

## Scope

`connector_runtime_launch_attestation.py` adds a versioned Ed25519 envelope
that signs both the content-addressed runtime inventory and the exact canonical
`RuntimeManifest` composition. The signed manifest includes the executable,
every host source, every sandbox destination, directory/file type and an
explicit read-only policy bit for every mount. Each mounted source must also
be located inside the inventoried runtime root and have a matching file or
directory entry in that signed inventory; an external or unmeasured mount
source is rejected.

Verification requires the caller's expected manifest and compares it with the
signed manifest before accepting the signature. It also checks that the signed
absolute executable path is exactly the executable-relative path under the
verified runtime root, then rebuilds and compares the on-disk inventory.

This prevents a valid inventory signature from being reused with a substituted
mount destination, source, mount type, executable or writable mount policy.
The manifest is serialized in canonical order from the already revalidated
immutable dataclasses; duplicate source/destination paths and noncanonical
forms fail closed.

## Security boundary

This is a signing and verification primitive, not a launch authorization.
It does not provision signing keys or trust roots, persist monotonic trust
generations, pin a production release authority, launch workers, bind a verified
file descriptor to the eventual exec operation, enforce mount flags in the OS,
or enforce network egress. It also does not close privileged-writer races by
itself. The caller must still establish protected package ownership and a
TOCTOU-safe verification-to-execution boundary.

The current implementation is a POSIX/Linux manifest format because the
existing `RuntimeManifest` and Bubblewrap launcher are Linux-specific. It is
not Windows isolation parity. ConnectorRegistry and production supervisor
integration remain disabled. PAPER-only operation and public unauthenticated
market data are unchanged.
