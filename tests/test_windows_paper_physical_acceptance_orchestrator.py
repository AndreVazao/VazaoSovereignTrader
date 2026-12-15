from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATOR = ROOT / "scripts" / "windows_paper_physical_acceptance.ps1"


def test_windows_paper_acceptance_orchestrator_is_single_interactive_fail_closed_entrypoint():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    for required in (
        "#requires -Version 5.1",
        "APPROVE PAPER INSTALL",
        "INSTALL PAPER",
        "pre_install_inventory",
        "backup_sha256",
        "SHA256-MANIFEST.json",
        "installer_sha256",
        "paper_config",
        "paper_health",
        "manual_restart_health",
        "graceful_stop",
        "PASS_WITH_REBOOT_CHECK_PENDING",
    ):
        assert required in script


def test_windows_paper_acceptance_orchestrator_enforces_paper_only_and_loopback():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    for required in (
        "$cfg.mode -ne 'PAPER'",
        "$cfg.radar.observational_only -ne $true",
        "$cfg.autonomous_execution.allow_real -ne $false",
        "$cfg.autonomous_execution.auto_promote_real -ne $false",
        "127.0.0.1",
        "Assert-NoCredentialValues $cfg",
        "no_autostart_after_install",
    ):
        assert required in script


def test_windows_paper_acceptance_orchestrator_never_installs_autostart_or_deletes_user_data():
    script = ORCHESTRATOR.read_text(encoding="utf-8").lower()
    assert "install_windows_autostart.ps1" not in script
    assert "register-scheduledtask" not in script
    assert "new-service" not in script
    assert "remove-item" not in script
    assert "stop-process" not in script
    assert "robocopy.exe" in script
    assert "reboot_check" in script


def test_windows_paper_acceptance_orchestrator_records_bounded_resource_and_cadence_evidence():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    for required in (
        "SessionMinutes",
        "private_bytes",
        "working_set_bytes",
        "cpu_pct_machine",
        "available_ram_bytes",
        "cadence_file_last_write_utc",
        "900MB",
        "300MB",
        "70",
        "EvidenceRoot",
    ):
        assert required in script


def test_windows_paper_acceptance_backup_destination_cannot_be_inside_source_data_roots():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "Documents\\VST-PAPER-Acceptance" in script
    assert "Evidence/backup destination must be outside" in script
    assert "VazaoSovereignTraderData" in script


def test_windows_paper_acceptance_backup_is_compared_to_preinstall_source_manifest():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "Backup does not match the pre-mutation source inventory" in script
    assert "sourceFile.sha256" in script
    assert "sourceFile.size" in script


def test_windows_paper_acceptance_config_handles_optional_sections_without_weakening_required_gates():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "function Get-OptionalProperty" in script
    assert "Assert-NoCredentialValues $cfg" in script
    assert "$cfg.autonomous_execution.allow_real -ne $false" in script


def test_windows_paper_acceptance_measures_aggregate_engine_and_worker_processes():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "function Get-VstProcessObjects" in script
    assert "vst_process_count" in script
    assert "totalPrivateBytes" in script
    assert "totalCpuDeltaSeconds" in script


def test_windows_paper_acceptance_reports_cadence_statistics_and_sustained_resource_limits():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "cadence_summary" in script
    assert "median_seconds" in script
    assert "p95_seconds" in script
    assert "worst_seconds" in script
    assert "$highPrivateSamples -ge 30" in script
    assert "$lowRamSamples -ge 6" in script
    assert "$highCpuSamples -ge 6" in script


def test_windows_paper_acceptance_process_inventory_returns_flat_empty_or_nonempty_arrays():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "return ,$found" not in script
    assert "return ,$items" not in script
    assert "function Get-VstProcessObjects" in script


def test_windows_paper_acceptance_requires_no_auto_launch_and_zero_workers_after_stop():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "no_auto_launch_after_install" in script
    assert "function Get-VstWorkerProcessObjects" in script
    assert "remainingWorkersAfterStop.Count -eq 0" in script
    assert "remainingWorkersAfterRestart.Count -eq 0" in script
    assert "api_host_retained_after_stop" in script
    assert "api_host_retained_after_restart_stop" in script


def test_windows_paper_acceptance_fail_closed_handler_is_safe_before_engine_start():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "$proc = $null\n$marketDataServiceProc = $null\n$script:MarketDataServiceProcess = $null\n$script:MarketDataSupervisorLaunchedByThisRun = $false\n$hostLaunchedByThisRun = $false\n$marketDataSupervisorLaunchedByThisRun = $false\n$script:MarketDataServiceStartedAtMs = [int64]0\n$apiBaseUri = $null\n$apiToken = $null\n$script:ValidatedEvidenceRoot = $null\ntry {" in script
    assert "catch {" in script
    assert "finally {" in script


def test_windows_paper_acceptance_checks_startup_folders_as_well_as_tasks_services_and_run_keys():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "startup_files" in script
    assert "Programs\\Startup" in script
    assert "startup_files).Count -eq 0" in script


def test_windows_paper_acceptance_fails_when_no_cadence_update_is_observed():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "Get-CadenceAssessment" in script
    assert "lastCadenceObservedUtc" in script
    assert "$lastCadenceUtc -ge $sessionStartedUtc" in script
    assert "cadenceAssessment.passed" in script
    assert "minimum_intervals = $MinimumIntervals" in script


def test_windows_paper_acceptance_pins_the_verified_baseline_and_installer_hash():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "CC46F47069B30A8BD107CE849C47BDE75A41B0937D01B1426BB80DCBDF2E8C11" in script
    assert "17a5bc94017bf7969d2a8dbc34fab7964207d4c8" in script
    assert "pinned_baseline_provenance" in script
    assert "pinned_installer_provenance" in script


def test_windows_paper_acceptance_verifies_existing_persistent_data_and_config_survive_install():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "function Assert-ExistingDataPreserved" in script
    assert "existing_user_data_preserved" in script
    assert "Installer removed existing user data/config file" in script
    assert "Installer modified existing user data/config file" in script


def test_windows_paper_acceptance_rejected_evidence_path_never_gets_written_to():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "$script:ValidatedEvidenceRoot = $null" in script
    assert "$script:ValidatedEvidenceRoot = $EvidenceRoot" in script
    assert "$reportRoot = Join-Path $env:USERPROFILE 'Documents\\VST-PAPER-Acceptance'" in script
    assert "Join-Path $reportRoot" in script


def test_windows_paper_acceptance_uses_health_body_and_configured_port():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "Test-HealthLivenessPayload $candidate" in script
    assert "Test-HealthPayload $healthPayload" in script
    assert "Test-HealthPayload $restartPayload" in script
    assert "Test-EngineStoppedHealthPayload $stopHealthPayload" in script
    assert "Test-EngineStoppedHealthPayload $restartStopHealthPayload" in script
    assert "api_port = $port" in script
    assert '$apiBaseUri = "http://127.0.0.1:$apiPort"' in script
    assert "Assert-PortAvailable $apiPort" in script
    assert "127.0.0.1:8765/health" not in script


def test_windows_paper_acceptance_recursively_rejects_nested_credentials_but_allows_env_references():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "function Assert-NoCredentialValues" in script
    assert "Assert-NoCredentialValues $value $childPath" in script
    assert "EndsWith('_env'" in script
    assert "Assert-NoCredentialValues $cfg" in script


def test_windows_paper_acceptance_rejects_raw_private_and_key_fields():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "private.?key" in script
    assert "|private|" in script
    assert "|key|" in script
    assert "|credential)" in script


def test_windows_paper_acceptance_assesses_cadence_before_first_stop():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assessment = script.index("$cadenceAssessment = Get-CadenceAssessment")
    first_stop = script.index("$stopResult = Invoke-AuthenticatedEngineStop")
    assert assessment < first_stop


def test_windows_paper_acceptance_empty_backup_manifest_is_valid_json_array():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "function Write-BackupManifest" in script
    assert "'[]' | Set-Content" in script
    assert "$verify = @()" in script
    assert "ConvertFrom-Json -InputObject $manifestJson" in script
    assert "$verify.Count -ne $manifest.Count" in script


def test_windows_paper_acceptance_start_stop_reuses_authenticated_api_host():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "function Invoke-AuthenticatedEngineStart" in script
    assert "function Invoke-AuthenticatedEngineStop" in script
    assert "Invoke-AuthenticatedEngineStart $apiBaseUri $apiToken" in script
    assert script.count("Invoke-AuthenticatedEngineStop $apiBaseUri $apiToken") >= 2
    assert script.count("-File $stopScript") >= 2
    assert script.count("Start-Process -FilePath $engine") == 1
    assert script.count("Assert-PortAvailable $apiPort") == 1
    assert "api_host_process" in script
    assert "$proc.CloseMainWindow()" not in script
    assert "WaitForExit" not in script
    assert "Stop-Process" not in script


def test_windows_paper_acceptance_evidence_requires_operator_approval():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "$script:OperatorApproved = $false" in script
    assert "$script:OperatorApproved = $approvalAccepted" in script
    assert "if ($script:OperatorApproved) {" in script


def test_windows_paper_acceptance_ram_threshold_is_documented_and_realistic():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "2560MB" in script
    assert "minimum 2.5 GiB for nominal 3 GB PCs" in script


def test_windows_paper_acceptance_approval_and_ram_predicates_are_executable_helpers():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "Test-OperatorApproval $approval" in script
    assert "Test-MinimumPhysicalRam ([int64]$cs.TotalPhysicalMemory)" in script
    assert "$script:OperatorApproved = $approvalAccepted" in script


def test_windows_paper_acceptance_engine_stop_does_not_terminate_local_api_host():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "api_host_retained_after_stop" in script
    assert "api_host_retained_after_restart_stop" in script
    assert "RUNNING_FOR_LOCAL_CONTROL" in script
    assert "Test-EngineStoppedHealthPayload" in script
    assert "$proc.CloseMainWindow()" not in script
    assert "WaitForExit" not in script


def test_windows_paper_acceptance_preflight_requires_available_ram_and_backup_capacity():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "function Test-MinimumAvailableRam" in script
    assert "minimum_available_ram" in script
    assert "Test-MinimumAvailableRam $availableRamBytes" in script
    assert "$backupBytes + 2GB" in script
    assert "minimum_free_disk" in script
    assert "evidenceDriveIsFixed" in script


def test_windows_paper_acceptance_creates_only_the_local_vst_token_and_passes_it_to_child_host():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "ensure_windows_token.ps1" in script
    assert "CONFIGURE LOCAL TOKEN" in script
    assert "VST_LOCAL_TOKEN" in script
    assert "SetEnvironmentVariable($tokenEnvName, $apiToken, 'Process')" in script
    assert "$script:Evidence.apiToken" not in script
    assert "127.0.0.1" in script


def test_windows_paper_acceptance_requires_explicit_external_checkout_and_artifact_backup_acknowledgement():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "EXTERNAL BACKUP VERIFIED" in script
    assert "NO EXTERNAL ROOTS" in script
    assert "external_backup_acknowledgement" in script


def test_windows_paper_acceptance_autostart_scan_checks_task_arguments_and_shortcut_targets():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "$_.Actions" in script
    assert "$_.Arguments" in script
    assert "$_.TaskPath" in script
    assert "$shortcut.TargetPath" in script
    assert "CurrentVersion\\RunOnce" in script
    assert "-File -Recurse -Force" in script


def test_windows_paper_acceptance_starts_and_stops_public_market_data_supervisor_twice():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "function Test-MarketDataServiceHealthPayload" in script
    assert "function Start-MarketDataService" in script
    assert "function Wait-MarketDataServiceStopped" in script
    assert "VazaoSovereignTrader-MarketDataService.exe" in script
    assert "market_data_service_health.json" in script
    assert "market_data_health.json" in script
    assert "$Payload.timestamp_ms" in script
    assert "$script:MarketDataServiceStartedAtMs" in script
    assert "$MaxAgeSeconds * 1000" in script
    assert "$script:MarketDataServiceStartedAtMs" in script
    assert "[int64]$payload.timestamp_ms -lt $script:MarketDataServiceStartedAtMs" in script
    assert "[int64]$payload.timestamp_ms -ge $script:MarketDataServiceStartedAtMs" in script
    assert script.count("Start-MarketDataService $installRoot $marketDataRoot") == 2
    assert script.count("Wait-MarketDataServiceStopped $marketDataServiceProc") >= 2
    assert "public_market_data_supervisor_running" in script
    assert "restart_public_market_data_supervisor_running" in script
    assert "restart_public_market_data_supervisor_stopped" in script


def test_windows_paper_acceptance_requires_typed_paper_authority_booleans_and_shutdown_budget():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "observational_only -isnot [bool]" in script
    assert "allow_real -isnot [bool]" in script
    assert "auto_promote_real -isnot [bool]" in script
    assert "fast_path.allow_real must be a JSON boolean false" in script
    assert "shutdown_budget_seconds" in script
    assert "stop_http_timeout_seconds" in script


def test_windows_paper_acceptance_scopes_token_to_child_and_restores_parent_environment():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "$previousProcessToken" in script
    assert "SetEnvironmentVariable($tokenEnvName, $apiToken, 'Process')" in script
    assert "SetEnvironmentVariable($tokenEnvName, $previousProcessToken, 'Process')" in script
    assert "Start-Process -FilePath $engine" in script


def test_windows_paper_acceptance_uses_monotonic_session_and_post_install_disk_gate():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "[Diagnostics.Stopwatch]::StartNew()" in script
    assert "$sessionStopwatch.Elapsed.TotalMinutes -lt $SessionMinutes" in script
    assert "post_install_free_disk" in script


def test_windows_paper_acceptance_rejects_external_vault_and_backups_effective_vault():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "function Get-EffectiveVaultPath" in script
    assert "VST_VAULT_PATH" in script
    assert "outside the backed-up LOCALAPPDATA data root" in script
    assert "effective_learning_vault_backed_up" in script


def test_windows_paper_acceptance_cleanup_never_stops_preexisting_processes():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "$hostLaunchedByThisRun -or $marketDataSupervisorLaunchedByThisRun -or $script:MarketDataSupervisorLaunchedByThisRun" in script
    assert "if ($hostLaunchedByThisRun -and $apiBaseUri" in script
    assert "if ($marketDataSupervisorLaunchedByThisRun -or $script:MarketDataSupervisorLaunchedByThisRun)" in script
    assert "Shutdown is unconfirmed. Verify engine and supervisor are OFF" in script


def test_windows_paper_acceptance_keeps_api_host_and_uses_same_host_restart():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "Assert-PortAvailable $apiPort" in script
    assert script.count("Assert-PortAvailable $apiPort") == 1
    assert "CloseMainWindow" not in script
    assert "Invoke-AuthenticatedEngineStart $apiBaseUri $apiToken" in script
    assert "api_host_retained_after_stop" in script
    assert "api_host_retained_after_restart_stop" in script


def test_windows_paper_acceptance_locks_staged_installer_and_cleans_partial_supervisor_start():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "verified-installer" in script
    assert "FileShare]::Read" in script
    assert "MarketDataServiceProcess = $serviceProc" in script
    assert "MarketDataSupervisorLaunchedByThisRun = $true" in script
    assert "Wait-MarketDataServiceStopped $script:MarketDataServiceProcess" in script


def test_windows_paper_acceptance_startup_scan_checks_generic_task_action_arguments():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "$_.Actions" in script
    assert "$_.Arguments" in script
    assert "$actionText -match 'VazaoSovereignTrader|VST'" in script
    assert "CurrentVersion\\RunOnce" in script
    assert "-File -Recurse -Force" in script


def test_windows_paper_acceptance_rejects_reparse_points_in_backup_roots():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "[IO.FileAttributes]::ReparsePoint" in script
    assert "backup root contains a junction/symlink" in script.lower()
    assert "$reparseEntries = @(Get-ChildItem -LiteralPath $root -Recurse -Force" in script


def test_windows_paper_acceptance_fixture_executes_typed_config_and_vault_checks():
    fixture = (ROOT / "tests" / "windows_paper_acceptance_fixtures.ps1").read_text(encoding="utf-8")
    assert "'Assert-PaperConfig','Get-EffectiveVaultPath'" in fixture
    assert "String-valued PAPER authority flags were incorrectly accepted" in fixture
    assert "External VST_VAULT_PATH override was not rejected" in fixture
    assert "StopApiFixture.timeout -ne 75" in fixture


def test_windows_paper_acceptance_preflight_ram_floor_matches_target_hardware():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "return ($AvailableRamBytes -ge 512MB)" in script
    assert "At least 512 MiB available RAM required before installation" in script


def test_windows_paper_acceptance_preserves_original_failure_during_cleanup():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "$originalFailureMessage = $_.Exception.Message" in script
    assert "$script:Evidence.failure = $originalFailureMessage" in script
    assert "failure_cleanup_error_type" in script


def test_windows_paper_acceptance_rechecks_ram_and_disk_after_install_and_uses_unique_staging():
    script = ORCHESTRATOR.read_text(encoding="utf-8")
    assert "post_install_available_ram" in script
    assert "post_install_free_disk" in script
    assert '("verified-installer-" + [DateTime]::UtcNow.ToString' in script
    assert "yyyyMMdd-HHmmss-fff" in script
