from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def test_windows_paper_acceptance_executable_powershell_fixtures():
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    if powershell is None:
        raise AssertionError("Windows PowerShell 5.1 is required for executable acceptance fixtures.")
    harness = ROOT / "tests" / "windows_paper_acceptance_fixtures.ps1"
    orchestrator = ROOT / "scripts" / "windows_paper_physical_acceptance.ps1"
    result = subprocess.run(
        [powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(harness),
         "-OrchestratorPath", str(orchestrator)],
        capture_output=True, text=True, timeout=90, check=False,
    )
    assert result.returncode == 0, result.stdout + "\n" + result.stderr
    assert "executable fixtures: PASS" in result.stdout
