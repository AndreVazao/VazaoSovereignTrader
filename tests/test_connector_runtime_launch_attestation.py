from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from PC_ENGINE.core.connector_runtime_launch_attestation import (
    RuntimeLaunchAttestationError,
    create_runtime_launch_attestation,
    verify_runtime_launch_attestation,
)
import PC_ENGINE.core.connector_runtime_manifest as runtime_manifest_module
from PC_ENGINE.core.connector_runtime_manifest import (
    RuntimeMount,
    build_runtime_manifest,
)
from PC_ENGINE.core.connector_runtime_attestation import (
    build_runtime_inventory,
    runtime_key_id,
)


@pytest.fixture
def signed_runtime(tmp_path, monkeypatch):
    # The production manifest intentionally rejects /tmp as a runtime source.
    # pytest places temporary fixtures there, so isolate this fixture-only path
    # policy while retaining all structural and ownership checks.
    monkeypatch.setattr(runtime_manifest_module, "_SENSITIVE_SOURCE_ROOTS", ())
    root = tmp_path / "runtime"
    root.mkdir(mode=0o700)
    executable = root / "bin" / "python"
    executable.parent.mkdir(mode=0o700)
    executable.write_bytes(b"python-runtime")
    executable.chmod(0o700)
    library = root / "lib" / "module.so"
    library.parent.mkdir(mode=0o700)
    library.write_bytes(b"extension")
    library.chmod(0o600)
    manifest = build_runtime_manifest(
        executable,
        required_mounts=[
            RuntimeMount(library, Path("/opt/vst/module.so"), False)
        ],
    )
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    inventory = build_runtime_inventory(
        root, executable_relative_path="bin/python"
    )
    envelope = create_runtime_launch_attestation(
        inventory, manifest, runtime_root=root, signing_key=private
    )
    return root, manifest, private, public, envelope


def _verify(root, manifest, public, envelope):
    return verify_runtime_launch_attestation(
        envelope,
        str(root),
        manifest,
        executable_relative_path="bin/python",
        trusted_public_keys={runtime_key_id(public): public},
    )


def test_launch_attestation_binds_exact_manifest_and_runtime(signed_runtime):
    root, manifest, _, public, envelope = signed_runtime
    verified = _verify(root, manifest, public, envelope)
    assert verified["executable"] == "bin/python"


def test_launch_attestation_rejects_changed_mount_destination(signed_runtime):
    root, manifest, _, public, envelope = signed_runtime
    mount = manifest.mounts[1]
    changed_mount = replace(mount, destination=Path("/opt/other/module.so"))
    changed_manifest = replace(
        manifest,
        mounts=(manifest.mounts[0], changed_mount),
    )
    with pytest.raises(
        RuntimeLaunchAttestationError,
        match="runtime_launch_attestation_manifest_mismatch",
    ):
        _verify(root, changed_manifest, public, envelope)


def test_launch_attestation_rejects_read_write_policy_tampering(signed_runtime):
    root, manifest, _, public, envelope = signed_runtime
    changed = dict(envelope)
    changed["manifest"] = {
        **envelope["manifest"],
        "mounts": [
            {**mount, "read_only": False}
            for mount in envelope["manifest"]["mounts"]
        ],
    }
    with pytest.raises(
        RuntimeLaunchAttestationError,
        match="runtime_launch_manifest_mount_invalid",
    ):
        verify_runtime_launch_attestation(
            changed,
            str(root),
            manifest,
            executable_relative_path="bin/python",
            trusted_public_keys={runtime_key_id(public): public},
        )


def test_launch_attestation_rejects_modified_manifest_inside_envelope(signed_runtime):
    root, manifest, _, public, envelope = signed_runtime
    changed = dict(envelope)
    changed["manifest"] = {
        **envelope["manifest"],
        "mounts": [
            {**mount, "destination": "/opt/changed/module.so"}
            if mount["source"].endswith("module.so") else mount
            for mount in envelope["manifest"]["mounts"]
        ],
    }
    with pytest.raises(
        RuntimeLaunchAttestationError,
        match="runtime_launch_attestation_manifest_mismatch",
    ):
        _verify(root, manifest, public, changed)


def test_launch_attestation_rejects_runtime_executable_path_substitution(signed_runtime):
    root, manifest, _, public, envelope = signed_runtime
    with pytest.raises(
        RuntimeLaunchAttestationError,
        match="runtime_launch_attestation_executable_path_mismatch",
    ):
        verify_runtime_launch_attestation(
            envelope,
            str(root),
            manifest,
            executable_relative_path="lib/module.so",
            trusted_public_keys={runtime_key_id(public): public},
        )


def test_launch_attestation_rejects_mount_source_outside_signed_inventory(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime_manifest_module, "_SENSITIVE_SOURCE_ROOTS", ())
    root = tmp_path / "runtime"
    root.mkdir(mode=0o700)
    executable = root / "python"
    executable.write_bytes(b"python")
    executable.chmod(0o700)
    external = tmp_path / "external.so"
    external.write_bytes(b"external")
    external.chmod(0o600)
    manifest = build_runtime_manifest(
        executable,
        required_mounts=[RuntimeMount(external, Path("/opt/vst/external.so"), False)],
    )
    inventory = build_runtime_inventory(root, executable_relative_path="python")
    private = Ed25519PrivateKey.generate()
    with pytest.raises(
        RuntimeLaunchAttestationError,
        match="runtime_launch_manifest_source_outside_inventory",
    ):
        create_runtime_launch_attestation(
            inventory, manifest, runtime_root=root, signing_key=private
        )


def test_launch_attestation_rejects_untrusted_key(signed_runtime):
    root, manifest, _, _, envelope = signed_runtime
    with pytest.raises(
        RuntimeLaunchAttestationError,
        match="runtime_launch_attestation_signer_untrusted",
    ):
        verify_runtime_launch_attestation(
            envelope,
            str(root),
            manifest,
            executable_relative_path="bin/python",
            trusted_public_keys={},
        )
