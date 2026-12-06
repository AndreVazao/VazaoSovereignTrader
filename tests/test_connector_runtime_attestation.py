from __future__ import annotations

import base64
import json
import os
from pathlib import Path

import pytest

import PC_ENGINE.core.connector_runtime_attestation as attestation_module
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from PC_ENGINE.core.connector_runtime_attestation import (
    RuntimeAttestationError,
    build_runtime_inventory,
    create_runtime_attestation,
    runtime_key_id,
    verify_runtime_attestation,
)


@pytest.fixture
def runtime_tree(tmp_path):
    root = tmp_path / "runtime"
    root.mkdir(mode=0o700)
    executable = root / "bin" / "python"
    executable.parent.mkdir(mode=0o700)
    executable.write_bytes(b"packaged-python-runtime")
    executable.chmod(0o700)
    library = root / "lib" / "python3.11" / "module.so"
    library.parent.mkdir(parents=True, mode=0o700)
    library.write_bytes(b"extension-module")
    library.chmod(0o600)
    return root, executable


@pytest.fixture
def signing_material():
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    key_id = runtime_key_id(public)
    return private, public, key_id


def _attest(root: Path, executable: Path, private, public: bytes):
    inventory = build_runtime_inventory(
        root,
        executable_relative_path=executable.relative_to(root).as_posix(),
    )
    envelope = create_runtime_attestation(inventory, signing_key=private)
    return inventory, envelope, {runtime_key_id(public): public}


def test_inventory_is_deterministic_and_covers_nested_runtime_files(runtime_tree):
    root, executable = runtime_tree
    first = build_runtime_inventory(root, executable_relative_path="bin/python")
    second = build_runtime_inventory(root, executable_relative_path="bin/python")

    assert first == second
    assert first["schema"] == "vst.runtime-inventory.v1"
    assert first["executable"] == "bin/python"
    assert [entry["path"] for entry in first["entries"]] == [
        ".", "bin", "bin/python", "lib", "lib/python3.11",
        "lib/python3.11/module.so",
    ]
    assert next(item for item in first["entries"] if item["path"] == "bin/python")["sha256"]


def test_signed_inventory_verifies_with_pinned_public_key(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, public, key_id = signing_material
    _, envelope, trust = _attest(root, executable, private, public)

    verified = verify_runtime_attestation(
        envelope,
        root,
        executable_relative_path="bin/python",
        trusted_public_keys=trust,
    )
    assert verified["executable"] == "bin/python"
    assert envelope["key_id"] == key_id


def test_inventory_rejects_modified_file_after_signing(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, public, _ = signing_material
    _, envelope, trust = _attest(root, executable, private, public)
    executable.write_bytes(b"substituted-runtime")

    with pytest.raises(RuntimeAttestationError, match="runtime_attestation_inventory_mismatch"):
        verify_runtime_attestation(
            envelope, root, executable_relative_path="bin/python",
            trusted_public_keys=trust,
        )


def test_inventory_rejects_added_file_after_signing(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, public, _ = signing_material
    _, envelope, trust = _attest(root, executable, private, public)
    extra = root / "bin" / "unexpected.so"
    extra.write_bytes(b"unlisted")
    extra.chmod(0o600)

    with pytest.raises(RuntimeAttestationError, match="runtime_attestation_inventory_mismatch"):
        verify_runtime_attestation(
            envelope, root, executable_relative_path="bin/python",
            trusted_public_keys=trust,
        )


def test_inventory_rejects_permission_drift(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, public, _ = signing_material
    _, envelope, trust = _attest(root, executable, private, public)
    executable.chmod(0o500)

    with pytest.raises(RuntimeAttestationError, match="runtime_attestation_inventory_mismatch"):
        verify_runtime_attestation(
            envelope, root, executable_relative_path="bin/python",
            trusted_public_keys=trust,
        )


def test_inventory_rejects_signature_tampering(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, public, _ = signing_material
    _, envelope, trust = _attest(root, executable, private, public)
    changed = dict(envelope)
    changed["signature"] = base64.b64encode(b"\x00" * 64).decode("ascii")

    with pytest.raises(RuntimeAttestationError, match="runtime_attestation_signature_invalid"):
        verify_runtime_attestation(
            changed, root, executable_relative_path="bin/python",
            trusted_public_keys=trust,
        )


def test_inventory_rejects_untrusted_signer(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, _, _ = signing_material
    inventory = build_runtime_inventory(root, executable_relative_path="bin/python")
    envelope = create_runtime_attestation(inventory, signing_key=private)

    with pytest.raises(RuntimeAttestationError, match="runtime_attestation_signer_untrusted"):
        verify_runtime_attestation(
            envelope, root, executable_relative_path="bin/python",
            trusted_public_keys={},
        )


def test_inventory_rejects_revoked_signing_key(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, public, key_id = signing_material
    _, envelope, trust = _attest(root, executable, private, public)

    with pytest.raises(RuntimeAttestationError, match="runtime_attestation_signing_key_revoked"):
        verify_runtime_attestation(
            envelope, root, executable_relative_path="bin/python",
            trusted_public_keys=trust, revoked_key_ids=frozenset({key_id}),
        )


def test_inventory_rejects_trust_store_key_id_mismatch(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, public, _ = signing_material
    _, envelope, _ = _attest(root, executable, private, public)
    other = Ed25519PrivateKey.generate().public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )

    with pytest.raises(RuntimeAttestationError, match="runtime_attestation_trust_store_key_mismatch"):
        verify_runtime_attestation(
            envelope, root, executable_relative_path="bin/python",
            trusted_public_keys={envelope["key_id"]: other},
        )


def test_inventory_rejects_duplicate_json_envelope_keys(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, public, _ = signing_material
    _, envelope, _ = _attest(root, executable, private, public)
    encoded = json.dumps(envelope, separators=(",", ":"))
    duplicate = encoded[:-1] + ',"schema":"vst.runtime-inventory.v1"}'

    with pytest.raises(RuntimeAttestationError, match="runtime_attestation_duplicate_json_key"):
        verify_runtime_attestation(
            duplicate, root, executable_relative_path="bin/python",
            trusted_public_keys={runtime_key_id(public): public},
        )


def test_inventory_rejects_symlink(runtime_tree):
    root, _ = runtime_tree
    outside = root.parent / "outside"
    outside.write_bytes(b"outside")
    (root / "bin" / "escape").symlink_to(outside)

    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_symlink_forbidden"):
        build_runtime_inventory(root, executable_relative_path="bin/python")


def test_inventory_rejects_hard_link(runtime_tree):
    root, _ = runtime_tree
    source = root / "lib" / "python3.11" / "module.so"
    alias = root / "lib" / "python3.11" / "alias.so"
    alias.hardlink_to(source)

    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_file_hard_linked"):
        build_runtime_inventory(root, executable_relative_path="bin/python")


def test_inventory_rejects_group_or_world_writable_entries(runtime_tree):
    root, _ = runtime_tree
    library = root / "lib" / "python3.11" / "module.so"
    library.chmod(0o666)

    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_file_group_or_world_writable"):
        build_runtime_inventory(root, executable_relative_path="bin/python")


def test_inventory_rejects_non_executable_entry(runtime_tree):
    root, executable = runtime_tree
    executable.chmod(0o600)

    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_executable_not_executable"):
        build_runtime_inventory(root, executable_relative_path="bin/python")


@pytest.mark.parametrize("relative", ["../python", "/bin/python", "bin/../python", ""])
def test_inventory_rejects_noncanonical_executable_path(runtime_tree, relative):
    root, _ = runtime_tree
    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_executable_path_invalid"):
        build_runtime_inventory(root, executable_relative_path=relative)


def test_inventory_rejects_symlinked_runtime_root(runtime_tree):
    root, _ = runtime_tree
    link = root.parent / "runtime-link"
    link.symlink_to(root, target_is_directory=True)

    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_root_symlink"):
        build_runtime_inventory(link, executable_relative_path="bin/python")


def test_inventory_rejects_missing_executable(runtime_tree):
    root, _ = runtime_tree
    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_executable_missing"):
        build_runtime_inventory(root, executable_relative_path="bin/not-python")


def test_inventory_rejects_oversized_envelope(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, public, _ = signing_material
    _, envelope, trust = _attest(root, executable, private, public)
    oversized = b" " * (16 * 1024 * 1024 + 1)

    with pytest.raises(RuntimeAttestationError, match="runtime_attestation_too_large"):
        verify_runtime_attestation(
            oversized, root, executable_relative_path="bin/python",
            trusted_public_keys=trust,
        )


def test_inventory_enforces_global_entry_limit_during_discovery(runtime_tree, monkeypatch):
    root, _ = runtime_tree
    monkeypatch.setattr(attestation_module, "_MAX_ENTRIES", 5)

    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_entry_limit_exceeded"):
        build_runtime_inventory(root, executable_relative_path="bin/python")


def test_inventory_enforces_total_file_bytes_before_hashing(runtime_tree, monkeypatch):
    root, _ = runtime_tree
    monkeypatch.setattr(attestation_module, "_MAX_TOTAL_FILE_BYTES", 10)

    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_byte_limit_exceeded"):
        build_runtime_inventory(root, executable_relative_path="bin/python")



def test_signer_rejects_malformed_inventory_before_signing(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, _, _ = signing_material
    inventory = build_runtime_inventory(root, executable_relative_path="bin/python")
    malformed = dict(inventory)
    malformed["entries"] = list(reversed(inventory["entries"]))

    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_entries_not_canonical"):
        create_runtime_attestation(malformed, signing_key=private)


def test_verifier_rejects_signed_noncanonical_inventory(runtime_tree, signing_material):
    root, executable = runtime_tree
    private, public, _ = signing_material
    inventory = build_runtime_inventory(root, executable_relative_path="bin/python")
    malformed = dict(inventory)
    malformed["entries"] = list(reversed(inventory["entries"]))
    envelope = create_runtime_attestation(inventory, signing_key=private)
    envelope["inventory"] = malformed
    envelope["signature"] = base64.b64encode(
        private.sign(attestation_module._DOMAIN + attestation_module._canonical_json(malformed))
    ).decode("ascii")

    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_entries_not_canonical"):
        verify_runtime_attestation(
            envelope, root, executable_relative_path="bin/python",
            trusted_public_keys={runtime_key_id(public): public},
        )



@pytest.mark.parametrize("target", ["executable", "entry"])
def test_signer_rejects_nul_bytes_in_inventory_paths(runtime_tree, signing_material, target):
    root, _ = runtime_tree
    private, _, _ = signing_material
    inventory = build_runtime_inventory(root, executable_relative_path="bin/python")
    malformed = dict(inventory)
    malformed["entries"] = [dict(entry) for entry in inventory["entries"]]
    if target == "executable":
        malformed["executable"] = "bin/python\x00"
    else:
        executable_entry = next(
            entry for entry in malformed["entries"] if entry["path"] == "bin/python"
        )
        executable_entry["path"] = "bin/python\x00"

    with pytest.raises(RuntimeAttestationError):
        create_runtime_attestation(malformed, signing_key=private)


def test_signer_rejects_inventory_file_size_overflow(runtime_tree, signing_material, monkeypatch):
    root, _, = runtime_tree
    private, _, _ = signing_material
    inventory = build_runtime_inventory(root, executable_relative_path="bin/python")
    monkeypatch.setattr(attestation_module, "_MAX_TOTAL_FILE_BYTES", 1)

    with pytest.raises(RuntimeAttestationError, match="runtime_inventory_byte_limit_exceeded"):
        create_runtime_attestation(inventory, signing_key=private)

def test_hashing_rejects_concurrent_file_growth_with_bounded_read(
    runtime_tree, monkeypatch
):
    _, executable = runtime_tree
    metadata = executable.lstat()
    original_read = os.read
    requested_sizes = []

    def simulate_growth_after_original_bytes(descriptor, size):
        requested_sizes.append(size)
        if len(requested_sizes) == 1:
            return original_read(descriptor, size)
        return b"x"

    monkeypatch.setattr(attestation_module.os, "read", simulate_growth_after_original_bytes)

    with pytest.raises(
        RuntimeAttestationError,
        match="runtime_inventory_file_changed_during_scan",
    ):
        attestation_module._hash_file(executable, metadata)

    assert requested_sizes == [metadata.st_size, 1]



def test_hashing_rejects_path_replacement_before_open(runtime_tree, monkeypatch):
    _, executable = runtime_tree
    original_open = os.open
    replaced = False

    def replace_before_open(path, flags, *args, **kwargs):
        nonlocal replaced
        if os.fspath(path) == os.fspath(executable) and not replaced:
            replacement = executable.with_name("replacement")
            replacement.write_bytes(b"attacker-controlled-runtime")
            replacement.chmod(0o700)
            os.replace(replacement, executable)
            replaced = True
        return original_open(path, flags, *args, **kwargs)

    metadata = executable.lstat()
    monkeypatch.setattr(attestation_module.os, "open", replace_before_open)
    with pytest.raises(
        RuntimeAttestationError,
        match="runtime_inventory_file_changed_during_scan",
    ):
        attestation_module._hash_file(executable, metadata)
    assert replaced


def test_hashing_rejects_path_replacement_during_read(runtime_tree, monkeypatch):
    _, executable = runtime_tree
    metadata = executable.lstat()
    original_read = os.read
    replaced = False

    def replace_after_read(descriptor, size):
        nonlocal replaced
        result = original_read(descriptor, size)
        if not replaced and result:
            replacement = executable.with_name("replacement")
            replacement.write_bytes(b"replacement-after-open")
            replacement.chmod(0o700)
            os.replace(replacement, executable)
            replaced = True
        return result

    monkeypatch.setattr(attestation_module.os, "read", replace_after_read)
    with pytest.raises(
        RuntimeAttestationError,
        match="runtime_inventory_file_replaced_during_scan",
    ):
        attestation_module._hash_file(executable, metadata)
    assert replaced


def test_inventory_rejects_runtime_directory_replacement_after_scan(
    runtime_tree, signing_material, monkeypatch
):
    root, executable = runtime_tree
    private, public, _ = signing_material
    inventory = build_runtime_inventory(root, executable_relative_path="bin/python")
    envelope = create_runtime_attestation(inventory, signing_key=private)
    trust = {runtime_key_id(public): public}
    original_hash = attestation_module._hash_file
    replaced = False

    def replace_directory_after_hash(path, before):
        nonlocal replaced
        result = original_hash(path, before)
        if not replaced:
            directory = root / "lib"
            moved = root / "lib-original"
            os.replace(directory, moved)
            directory.mkdir(mode=0o700)
            (directory / "injected.so").write_bytes(b"replacement")
            (directory / "injected.so").chmod(0o600)
            replaced = True
        return result

    monkeypatch.setattr(attestation_module, "_hash_file", replace_directory_after_hash)
    with pytest.raises(
        RuntimeAttestationError,
        match="runtime_inventory_directory_changed_during_scan",
    ):
        verify_runtime_attestation(
            envelope,
            root,
            executable_relative_path="bin/python",
            trusted_public_keys=trust,
        )
    assert replaced
