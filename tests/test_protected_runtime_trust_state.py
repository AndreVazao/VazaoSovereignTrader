from __future__ import annotations

import os
import stat

import pytest

import PC_ENGINE.core.protected_runtime_trust_state as trust_state

from PC_ENGINE.core.protected_runtime_trust_state import (
    PosixProtectedTrustStateStore,
    ProtectedTrustStateError,
)


pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX protected-state backend")


@pytest.fixture
def store(tmp_path):
    directory = tmp_path / "admin-state"
    directory.mkdir(mode=0o700)
    os.chmod(directory, 0o700)
    return PosixProtectedTrustStateStore(directory / "trust-state.json", expected_uid=os.getuid())


def test_initialization_is_exclusive_and_loads_canonical_state(store):
    state = store.initialize(generation=3)
    assert state["generation"] == 3
    assert store.load() == state
    with pytest.raises(ProtectedTrustStateError, match="already_initialized"):
        store.initialize(generation=3)


def test_advance_requires_strictly_increasing_generation(store):
    store.initialize(generation=3)
    with pytest.raises(ProtectedTrustStateError, match="generation_not_increasing"):
        store.advance(generation=3, revoked_key_ids=[])
    assert store.advance(generation=4, revoked_key_ids=[])["generation"] == 4


def test_revocations_are_monotonic(store):
    revoked = "a" * 64
    store.initialize(generation=3, revoked_key_ids=[revoked])
    with pytest.raises(ProtectedTrustStateError, match="revocation_rollback"):
        store.advance(generation=4, revoked_key_ids=[])
    assert store.load()["revoked_key_ids"] == [revoked]


def test_rejects_directory_permission_drift(store):
    store.initialize()
    os.chmod(store.directory, 0o750)
    with pytest.raises(ProtectedTrustStateError, match="directory_permissions_invalid"):
        store.load()


def test_rejects_state_file_mode_drift(store):
    store.initialize()
    os.chmod(store.path, 0o644)
    with pytest.raises(ProtectedTrustStateError, match="file_metadata_invalid"):
        store.load()


def test_rejects_symlink_state_file(store):
    store.initialize()
    original = store.path.read_bytes()
    store.path.unlink()
    target = store.directory / "target"
    target.write_bytes(original)
    os.chmod(target, 0o600)
    store.path.symlink_to(target)
    with pytest.raises(ProtectedTrustStateError, match="open_failed"):
        store.load()


def test_rejects_hard_link_state_file(store):
    store.initialize()
    linked = store.directory / "linked"
    os.link(store.path, linked)
    with pytest.raises(ProtectedTrustStateError, match="file_metadata_invalid"):
        store.load()


def test_corrupt_state_is_preserved_and_fails_closed(store):
    store.initialize()
    store.path.write_bytes(b'{"generation":1}')
    os.chmod(store.path, 0o600)
    before = store.path.read_bytes()
    with pytest.raises(ProtectedTrustStateError):
        store.load()
    assert store.path.read_bytes() == before


def test_rejects_noncanonical_revocation_list(store):
    with pytest.raises(ProtectedTrustStateError, match="revocations_not_canonical"):
        store.initialize(generation=1, revoked_key_ids=["b" * 64, "a" * 64])


def test_directory_and_state_modes_are_exact(store):
    store.initialize()
    assert stat.S_IMODE(store.directory.stat().st_mode) == 0o700
    assert stat.S_IMODE(store.path.stat().st_mode) == 0o600



def test_atomic_write_failure_removes_temporary_file(store, monkeypatch):
    def fail_write(_fd, _data):
        raise OSError("simulated disk write failure")

    monkeypatch.setattr(trust_state.os, "write", fail_write)
    with pytest.raises(ProtectedTrustStateError, match="atomic_write_failed"):
        store.initialize()

    assert not store.path.exists()
    assert list(store.directory.glob(".trust-state-*.tmp")) == []



def test_rejects_lock_file_permission_drift(store):
    store.initialize()
    os.chmod(store.lock_path, 0o644)
    with pytest.raises(ProtectedTrustStateError, match="lock_metadata_invalid"):
        store.load()


def test_rejects_lock_file_symlink(store):
    store.initialize()
    store.lock_path.unlink()
    target = store.directory / "lock-target"
    target.write_bytes(b"")
    os.chmod(target, 0o600)
    store.lock_path.symlink_to(target)
    with pytest.raises(ProtectedTrustStateError, match="lock_open_failed"):
        store.load()


def test_rejects_lock_file_hard_link(store):
    store.initialize()
    linked = store.directory / "lock-linked"
    os.link(store.lock_path, linked)
    with pytest.raises(ProtectedTrustStateError, match="lock_metadata_invalid"):
        store.load()


def test_rejects_oversized_state_before_reading(store):
    store.initialize()
    store.path.write_bytes(b"x" * (64 * 1024 + 1))
    os.chmod(store.path, 0o600)
    with pytest.raises(ProtectedTrustStateError, match="file_metadata_invalid"):
        store.load()


def test_rejects_duplicate_json_keys(store):
    store.initialize()
    store.path.write_bytes(
        b'{"generation":1,"generation":2,"revoked_key_ids":[],"schema":"vst.protected-trust-state.v1"}'
    )
    os.chmod(store.path, 0o600)
    with pytest.raises(ProtectedTrustStateError, match="duplicate_key"):
        store.load()


def test_lock_failure_closes_open_descriptor(store, monkeypatch):
    store.initialize()
    closed = []
    real_close = trust_state.os.close

    def fail_flock(_fd, _operation):
        raise OSError("simulated flock failure")

    def record_close(fd):
        closed.append(fd)
        return real_close(fd)

    monkeypatch.setattr(trust_state.fcntl, "flock", fail_flock)
    monkeypatch.setattr(trust_state.os, "close", record_close)
    with pytest.raises(ProtectedTrustStateError, match="lock_failed"):
        store._locked()
    assert len(closed) == 1



def test_atomic_replace_failure_removes_temporary_file(store, monkeypatch):
    def fail_replace(_source, _destination):
        raise OSError("simulated atomic replace failure")

    monkeypatch.setattr(trust_state.os, "replace", fail_replace)
    with pytest.raises(ProtectedTrustStateError, match="atomic_write_failed"):
        store.initialize()

    assert not store.path.exists()
    assert list(store.directory.glob(".trust-state-*.tmp")) == []


def test_oversized_encoded_state_is_rejected_without_replacing_current_state(store):
    store.initialize()
    before = store.path.read_bytes()
    revoked = [f"{index:064x}" for index in range(1100)]
    with pytest.raises(ProtectedTrustStateError, match="size_limit_exceeded"):
        store.advance(generation=2, revoked_key_ids=revoked)
    assert store.path.read_bytes() == before
    assert store.load()["generation"] == 1


def test_fifo_state_path_is_rejected_without_blocking(store):
    if not hasattr(os, "mkfifo"):
        pytest.skip("FIFO is unavailable on this platform")
    store.initialize()
    store.path.unlink()
    os.mkfifo(store.path, 0o600)
    with pytest.raises(ProtectedTrustStateError, match="file_metadata_invalid"):
        store.load()


def test_rejects_symlinked_directory_ancestor(tmp_path):
    real_directory = tmp_path / "real-admin"
    real_directory.mkdir(mode=0o700)
    os.chmod(real_directory, 0o700)
    redirected = tmp_path / "redirected"
    redirected.symlink_to(real_directory, target_is_directory=True)
    candidate = PosixProtectedTrustStateStore(
        redirected / "trust-state.json", expected_uid=os.getuid()
    )
    with pytest.raises(
        ProtectedTrustStateError, match="directory_ancestor_type_invalid"
    ):
        candidate.initialize()


def test_rejects_group_or_world_writable_directory_ancestor(tmp_path):
    unsafe = tmp_path / "unsafe-ancestor"
    unsafe.mkdir(mode=0o777)
    os.chmod(unsafe, 0o777)
    candidate = PosixProtectedTrustStateStore(
        unsafe / "admin-state" / "trust-state.json", expected_uid=os.getuid()
    )
    with pytest.raises(
        ProtectedTrustStateError, match="directory_ancestor_permissions_invalid"
    ):
        candidate.initialize()


def test_rejects_relative_or_parent_traversal_paths(tmp_path):
    with pytest.raises(ProtectedTrustStateError, match="path_invalid"):
        PosixProtectedTrustStateStore("relative/trust-state.json")
    with pytest.raises(ProtectedTrustStateError, match="path_invalid"):
        PosixProtectedTrustStateStore(tmp_path / ".." / "trust-state.json")


def test_rejects_unsafe_filesystem_root_ancestor(tmp_path, monkeypatch):
    from types import SimpleNamespace

    directory = tmp_path / "admin-state"
    directory.mkdir(mode=0o700)
    os.chmod(directory, 0o700)
    candidate = PosixProtectedTrustStateStore(
        directory / "trust-state.json", expected_uid=os.getuid()
    )
    original_lstat = trust_state.os.lstat

    def fake_lstat(path, *args, **kwargs):
        if os.fspath(path) == os.path.sep:
            return SimpleNamespace(
                st_mode=stat.S_IFDIR | 0o777,
                st_uid=os.getuid(),
            )
        return original_lstat(path, *args, **kwargs)

    monkeypatch.setattr(trust_state.os, "lstat", fake_lstat)
    with pytest.raises(
        ProtectedTrustStateError,
        match="directory_ancestor_permissions_invalid",
    ):
        candidate.initialize()


def test_rejects_state_filename_reserved_for_lock_namespace(tmp_path):
    with pytest.raises(
        ProtectedTrustStateError,
        match="lock_name_reserved",
    ):
        PosixProtectedTrustStateStore(
            tmp_path / "trust-state.json.lock",
            expected_uid=os.getuid(),
        )


def test_legacy_state_migrates_on_next_monotonic_advance(store):
    legacy = (
        b'{"generation":3,"revoked_key_ids":[],"schema":"vst.protected-trust-state.v1"}'
    )
    store.path.write_bytes(legacy)
    os.chmod(store.path, 0o600)
    loaded = store.load()
    assert loaded["generation"] == 3
    assert loaded["bundle_sha256"] is None

    digest = "a" * 64
    updated = store.advance(
        generation=4, revoked_key_ids=[], bundle_sha256=digest
    )
    assert updated["bundle_sha256"] == digest
    assert store.load()["bundle_sha256"] == digest


def test_rejects_invalid_bundle_digest_without_state_mutation(store):
    store.initialize(generation=3)
    before = store.path.read_bytes()
    with pytest.raises(ProtectedTrustStateError, match="bundle_digest_invalid"):
        store.advance(
            generation=4, revoked_key_ids=[], bundle_sha256="not-a-sha256"
        )
    assert store.path.read_bytes() == before
    assert store.load()["generation"] == 3


def test_rejects_null_revocation_collection_as_protected_state_corruption(store):
    store.initialize()
    store.path.write_bytes(
        b'{"bundle_sha256":null,"generation":1,"revoked_key_ids":null,"schema":"vst.protected-trust-state.v2"}'
    )
    os.chmod(store.path, 0o600)
    with pytest.raises(ProtectedTrustStateError, match="revocations_invalid"):
        store.load()
