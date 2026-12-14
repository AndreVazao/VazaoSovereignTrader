from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT = ROOT / "docs" / "WINDOWS10_PAPER_PHYSICAL_ACCEPTANCE_2026-12-14.md"


def test_physical_acceptance_checkpoint_pins_exact_baseline_and_installer_provenance():
    document = CHECKPOINT.read_text(encoding="utf-8")
    assert "17a5bc94017bf7969d2a8dbc34fab7964207d4c8" in document
    assert "49270884265" in document
    assert "16743129537" in document
    assert "CC46F47069B30A8BD107CE849C47BDE75A41B0937D01B1426BB80DCBDF2E8C11" in document
    assert "fully green on the exact baseline SHA" in document


def test_physical_acceptance_checkpoint_requires_backup_and_paper_fail_closed_gates():
    document = CHECKPOINT.read_text(encoding="utf-8").lower()
    for required in (
        "read-only pre-install inventory",
        "verified backup before any mutation",
        "sha-256",
        "pragma integrity_check",
        "mode = paper",
        "autonomous_execution.allow_real = false",
        "autonomous_execution.auto_promote_real = false",
        "127.0.0.1",
        "graceful stop",
        "reboot test",
        "learning vault backup/restore drill",
        "rollback",
        "any failed, missing, ambiguous or unmeasured gate is fail",
    ):
        assert required in document


def test_physical_acceptance_checkpoint_never_authorizes_unattended_or_live_operation():
    document = CHECKPOINT.read_text(encoding="utf-8").lower()
    assert "does not authorize live/real" in document
    assert "no unattended boot execution" in document
    assert "reboot must leave vst stopped" in document
    assert "do not install/enable" in document
    assert "merge: not authorized" in document
    assert "real orders" in document
