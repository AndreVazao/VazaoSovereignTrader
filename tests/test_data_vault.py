from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

import PC_ENGINE.core.data_vault as data_vault
from PC_ENGINE.core.data_vault import (
    MANIFEST_FILENAME,
    VAULT_DIRNAME,
    VaultManifestError,
    default_vault_path,
    legacy_vault_path,
    initialize_vault,
    validate_vault,
)


def test_windows_vault_is_outside_install_and_uses_stable_user_data_path(tmp_path: Path):
    path = default_vault_path(
        environ={"LOCALAPPDATA": str(tmp_path / "AppData" / "Local")},
        system="Windows",
        home=tmp_path,
    )
    assert path == tmp_path / "AppData" / "Local" / "VazaoSovereignTraderData" / "vault"
    assert path != tmp_path / "AppData" / "Local" / "VazaoSovereignTrader" / "vault"
    assert "Program Files" not in str(path)


def test_legacy_windows_vault_is_discoverable_without_being_the_new_default(tmp_path: Path):
    env = {"LOCALAPPDATA": str(tmp_path / "AppData" / "Local")}
    current = default_vault_path(environ=env, system="Windows", home=tmp_path)
    legacy = legacy_vault_path(environ=env, system="Windows", home=tmp_path)
    assert legacy == tmp_path / "AppData" / "Local" / "VazaoSovereignTrader" / "vault"
    assert current != legacy


def test_linux_vault_respects_xdg_data_home(tmp_path: Path):
    path = default_vault_path(
        environ={"XDG_DATA_HOME": str(tmp_path / "xdg")},
        system="Linux",
        home=tmp_path,
    )
    assert path == tmp_path / "xdg" / "vazaosovereigntraderdata" / "vault"


def test_initialize_vault_creates_layout_and_validates(tmp_path: Path):
    root = tmp_path / "persistent-vault"
    result = initialize_vault(root)
    assert Path(result["root"]) == root.resolve()
    assert validate_vault(root)["status"] == "healthy"
    assert (root / MANIFEST_FILENAME).is_file()
    assert (root / "learning").is_dir()
    assert (root / "backups").is_dir()


def test_initialize_vault_preserves_existing_learning_files_and_creation_time(tmp_path: Path):
    root = tmp_path / "vault"
    initialize_vault(root)
    learning_db = root / "learning" / "learning.sqlite3"
    learning_db.write_bytes(b"existing-test-data")
    first = json.loads((root / MANIFEST_FILENAME).read_text(encoding="utf-8"))
    second = initialize_vault(root)
    after = json.loads((root / MANIFEST_FILENAME).read_text(encoding="utf-8"))
    assert learning_db.read_bytes() == b"existing-test-data"
    assert after["created_at_unix"] == first["created_at_unix"]
    assert second["manifest"]["preservation_policy"] == "preserve_on_upgrade_and_uninstall"


def test_initialize_vault_fails_closed_and_preserves_corrupt_manifest_bytes(tmp_path: Path):
    root = tmp_path / "vault"
    root.mkdir()
    original = b'{ "schema_version": 1, "evidence": "retain-me", broken'
    manifest = root / MANIFEST_FILENAME
    manifest.write_bytes(original)

    with pytest.raises(VaultManifestError) as error:
        initialize_vault(root)

    assert error.value.reason == "vault_manifest_unreadable"
    assert manifest.read_bytes() == original
    assert not list(root.glob(".vault_manifest.*.tmp"))
    assert not any((root / name).exists() for name in ("learning", "backups", "imports", "exports", "logs"))


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {"schema_version": 2, "evidence": "retain-me"},
        {"schema_version": True, "evidence": "retain-me"},
        {"schema_version": 1, "incomplete": True},
    ],
)
def test_initialize_vault_preserves_unsupported_or_invalid_manifest(tmp_path: Path, payload):
    root = tmp_path / "vault"
    root.mkdir()
    original = json.dumps(payload).encode("utf-8")
    manifest = root / MANIFEST_FILENAME
    manifest.write_bytes(original)

    with pytest.raises(VaultManifestError) as error:
        initialize_vault(root)

    assert error.value.reason == "vault_manifest_schema_invalid"
    assert manifest.read_bytes() == original


def test_validate_vault_is_read_only_when_missing(tmp_path: Path):
    root = tmp_path / "not-created"
    result = validate_vault(root)
    assert result["status"] == "missing"
    assert not root.exists()


def test_validate_vault_rejects_corrupt_manifest(tmp_path: Path):
    root = tmp_path / "vault"
    initialize_vault(root)
    (root / MANIFEST_FILENAME).write_text("{broken", encoding="utf-8")
    result = validate_vault(root)
    assert result["status"] == "invalid"
    assert result["reason"] == "vault_manifest_unreadable"


def test_initialize_vault_does_not_rewrite_an_existing_manifest(tmp_path: Path):
    root = tmp_path / "vault"
    initialize_vault(root)
    manifest = root / MANIFEST_FILENAME
    original = manifest.read_bytes()

    initialize_vault(root)

    assert manifest.read_bytes() == original


def test_initialize_vault_rejects_manifest_symlink_without_touching_target(tmp_path: Path):
    root = tmp_path / "vault"
    root.mkdir()
    target = tmp_path / "evidence.json"
    original = b'{"preserve":"original target"}'
    target.write_bytes(original)
    manifest = root / MANIFEST_FILENAME
    try:
        manifest.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is not permitted on this host")

    with pytest.raises(VaultManifestError) as error:
        initialize_vault(root)

    assert error.value.reason == "vault_manifest_symlink"
    assert manifest.is_symlink()
    assert target.read_bytes() == original


def test_initialize_vault_rejects_manifest_hardlink_without_touching_evidence(tmp_path: Path):
    root = tmp_path / "vault"
    root.mkdir()
    evidence = tmp_path / "evidence.json"
    original = b'{"preserve":"hardlink evidence"}'
    evidence.write_bytes(original)
    manifest = root / MANIFEST_FILENAME
    try:
        manifest.hardlink_to(evidence)
    except (OSError, NotImplementedError):
        pytest.skip("hard links are not supported on this host")

    with pytest.raises(VaultManifestError) as error:
        initialize_vault(root)

    assert error.value.reason == "vault_manifest_hardlinked"
    assert manifest.read_bytes() == original
    assert evidence.read_bytes() == original


def test_concurrent_vault_initialization_creates_one_valid_manifest(tmp_path: Path):
    root = tmp_path / "vault"
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: initialize_vault(root), range(8)))

    manifest = root / MANIFEST_FILENAME
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    assert all(result["manifest"] == payload for result in results)
    assert manifest.stat().st_nlink == 1



def test_manifest_reader_detects_same_size_in_place_mutation(tmp_path: Path, monkeypatch):
    if not hasattr(os, "pwrite"):
        pytest.skip("pwrite is unavailable on this platform")
    root = tmp_path / "vault"
    initialize_vault(root)
    manifest = root / MANIFEST_FILENAME
    original = manifest.read_bytes()
    assert original.endswith(b"\n")
    descriptor = os.open(manifest, os.O_RDONLY)
    real_read = os.read
    mutated = False

    def mutate_before_read(fd: int, size: int) -> bytes:
        nonlocal mutated
        if not mutated:
            mutated = True
            writer = os.open(manifest, os.O_WRONLY)
            try:
                os.pwrite(writer, b" ", len(original) - 1)
                os.fsync(writer)
            finally:
                os.close(writer)
        return real_read(fd, size)

    monkeypatch.setattr(data_vault.os, "read", mutate_before_read)
    with pytest.raises(VaultManifestError) as error:
        data_vault._read_manifest_fd(manifest, descriptor)

    assert error.value.reason == "vault_manifest_changed_during_read"
    assert manifest.stat().st_size == len(original)
    assert manifest.read_bytes() == original[:-1] + b" "


def test_manifest_reader_bounds_memory_when_file_grows_during_read(tmp_path: Path, monkeypatch):
    root = tmp_path / "vault"
    initialize_vault(root)
    manifest = root / MANIFEST_FILENAME
    original_size = manifest.stat().st_size
    descriptor = os.open(manifest, os.O_RDONLY)
    real_read = os.read
    appended = False
    consumed = 0

    def append_before_read(fd: int, size: int) -> bytes:
        nonlocal appended, consumed
        if not appended:
            appended = True
            writer = os.open(manifest, os.O_WRONLY | os.O_APPEND)
            try:
                os.write(writer, b"x" * (2 * 1024 * 1024))
                os.fsync(writer)
            finally:
                os.close(writer)
        data = real_read(fd, size)
        consumed += len(data)
        return data

    monkeypatch.setattr(data_vault.os, "read", append_before_read)
    with pytest.raises(VaultManifestError) as error:
        data_vault._read_manifest_fd(manifest, descriptor)

    assert error.value.reason == "vault_manifest_changed_during_read"
    assert appended
    assert consumed <= original_size + 1
    assert manifest.stat().st_size == original_size + (2 * 1024 * 1024)

