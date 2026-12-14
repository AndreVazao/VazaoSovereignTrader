#requires -Version 5.1
<#
.SYNOPSIS
  Single-entry, operator-approved Windows 10 PAPER physical acceptance.
.DESCRIPTION
  Fail-closed workflow. No LIVE mode, exchange credentials, real orders,
  scheduled tasks, services, startup entries, reboot automation or data deletion.
  Run from an interactive Windows PowerShell 5.1 console as the normal user.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$InstallerPath,
    [Parameter(Mandatory = $true)][ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedInstallerSha256,
    [Parameter(Mandatory = $true)][ValidatePattern('^[A-Fa-f0-9]{40}$')][string]$ExpectedBaselineSha,
    [ValidateRange(1, 120)][int]$SessionMinutes = 30,
    [string]$EvidenceRoot = (Join-Path $env:USERPROFILE 'Documents\VST-PAPER-Acceptance')
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
$PinnedInstallerSha256 = 'CC46F47069B30A8BD107CE849C47BDE75A41B0937D01B1426BB80DCBDF2E8C11'
$PinnedBaselineSha = '17a5bc94017bf7969d2a8dbc34fab7964207d4c8'
$script:OperatorApproved = $false
$script:Evidence = [ordered]@{
    schema_version = 1
    started_utc = [DateTime]::UtcNow.ToString('o')
    mode = 'PAPER'
    baseline_sha = $ExpectedBaselineSha.ToLowerInvariant()
    installer = $null
    gates = @()
    samples = @()
    result = 'FAIL'
}
function Add-Gate([string]$Name, [bool]$Passed, [string]$Detail) {
    $script:Evidence.gates += [ordered]@{
        name = $Name; result = $(if ($Passed) { 'PASS' } else { 'FAIL' })
        detail = $Detail; timestamp_utc = [DateTime]::UtcNow.ToString('o')
    }
    if (-not $Passed) { throw "FAIL-CLOSED gate '$Name': $Detail" }
}
function Get-Sha256([string]$Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()
}
function Get-VstProcessObjects {
    $names = @('VazaoSovereignTrader', 'VazaoSovereignTrader-MarketData',
        'VazaoSovereignTrader-MarketDataService', 'VazaoSovereignTrader-Radar',
        'VazaoSovereignTrader-TopOfBook', 'VazaoSovereignTrader-L2',
        'VazaoSovereignTrader-L2Research')
    $items = @()
    foreach ($name in $names) {
        $items += @(Get-Process -Name $name -ErrorAction SilentlyContinue)
    }
    return $items
}
function Get-VstProcesses {
    $names = @('VazaoSovereignTrader', 'VazaoSovereignTrader-MarketData',
        'VazaoSovereignTrader-MarketDataService', 'VazaoSovereignTrader-Radar',
        'VazaoSovereignTrader-TopOfBook', 'VazaoSovereignTrader-L2',
        'VazaoSovereignTrader-L2Research')
    $found = @()
    foreach ($name in $names) {
        foreach ($p in @(Get-Process -Name $name -ErrorAction SilentlyContinue)) {
            $found += [ordered]@{ name = $p.ProcessName; pid = $p.Id
                working_set_bytes = [int64]$p.WorkingSet64
                private_bytes = [int64]$p.PrivateMemorySize64 }
        }
    }
    return $found
}
function Get-StartupInventory {
    $tasks = @()
    if (Get-Command Get-ScheduledTask -ErrorAction SilentlyContinue) {
        $tasks = @(Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object {
            $_.TaskName -match 'VazaoSovereignTrader|VST' -or
            ($_.Actions.Execute -join ' ') -match 'VazaoSovereignTrader|VST'
        } | ForEach-Object { [ordered]@{ task = $_.TaskName; state = [string]$_.State } })
    }
    $services = @(Get-CimInstance Win32_Service | Where-Object {
        $_.Name -match 'VazaoSovereignTrader|VST' -or
        $_.PathName -match 'VazaoSovereignTrader|VST'
    } | ForEach-Object { [ordered]@{ name = $_.Name; state = $_.State; start_mode = $_.StartMode } })
    $startupFiles = @()
    foreach ($startupDir in @(
        (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup'),
        (Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Programs\Startup')
    )) {
        if (Test-Path -LiteralPath $startupDir -PathType Container) {
            foreach ($file in @(Get-ChildItem -LiteralPath $startupDir -File -Force -ErrorAction Stop)) {
                if ($file.Name -match 'VST|VazaoSovereignTrader') {
                    $startupFiles += [ordered]@{ path = $file.FullName; name = $file.Name }
                }
            }
        }
    }
    $runKeys = @()
    foreach ($key in @(
        'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run',
        'HKLM:\Software\Microsoft\Windows\CurrentVersion\Run',
        'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run'
    )) {
        if (Test-Path $key) {
            $props = Get-ItemProperty -LiteralPath $key
            foreach ($prop in $props.PSObject.Properties) {
                if ($prop.Name -match 'VST|VazaoSovereignTrader' -or
                    [string]$prop.Value -match 'VST|VazaoSovereignTrader') {
                    $runKeys += [ordered]@{ key = $key; name = $prop.Name }
                }
            }
        }
    }
    return [ordered]@{ scheduled_tasks = $tasks; services = $services; run_entries = $runKeys; startup_files = $startupFiles }
}
function Get-Inventory {
    $os = Get-CimInstance Win32_OperatingSystem
    $cs = Get-CimInstance Win32_ComputerSystem
    $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
    $disk = Get-CimInstance Win32_LogicalDisk -Filter ("DeviceID='" + $env:SystemDrive + "'")
    $install = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'
    $data = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData'
    $fileHashes = @()
    foreach ($root in @($install, $data)) {
        if (Test-Path -LiteralPath $root -PathType Container) {
            foreach ($f in @(Get-ChildItem -LiteralPath $root -File -Recurse -Force -ErrorAction Stop)) {
                $fileHashes += [ordered]@{ path = $f.FullName; size = [int64]$f.Length
                    last_write_utc = $f.LastWriteTimeUtc.ToString('o')
                    sha256 = Get-Sha256 $f.FullName }
            }
        }
    }
    return [ordered]@{
        captured_utc = [DateTime]::UtcNow.ToString('o')
        os = [ordered]@{ caption = $os.Caption; version = $os.Version
            build = $os.BuildNumber; architecture = $os.OSArchitecture }
        hardware = [ordered]@{ ram_bytes = [int64]$cs.TotalPhysicalMemory
            available_ram_bytes = [int64]$os.FreePhysicalMemory * 1024
            cpu = $cpu.Name; logical_cores = [int]$cs.NumberOfLogicalProcessors
            system_drive_free_bytes = if ($disk) { [int64]$disk.FreeSpace } else { 0 } }
        processes = @(Get-VstProcesses)
        startup = Get-StartupInventory
        file_hashes = $fileHashes
        install_root = $install; data_root = $data
    }
}
function Test-HealthPayload($Payload) {
    return ($null -ne $Payload -and [string]$Payload.service -ceq 'VazaoSovereignTrader' -and
        [string]$Payload.mode -ceq 'PAPER' -and $Payload.engine_running -eq $true)
}
function Assert-NoCredentialValues($Node, [string]$Path = 'root') {
    if ($null -eq $Node) { return }
    if ($Node -is [System.Collections.IDictionary]) {
        foreach ($key in $Node.Keys) {
            $name = [string]$key; $value = $Node[$key]; $childPath = "$Path.$name"
            if ($name -match '(?i)(api.?key|secret|passphrase|token|password)' -and $name -notmatch '(?i)_env
    if ($null -eq $Object) { return $null }
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}
function Assert-PaperConfig([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { throw "Missing local config: $Path" }
    $cfg = Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -ErrorAction Stop
    if ([string]$cfg.mode -ne 'PAPER') { throw 'Config mode must be explicitly PAPER.' }
    if ($null -eq $cfg.radar -or $cfg.radar.observational_only -ne $true) {
        throw 'radar.observational_only must be explicitly true.'
    }
    if ($null -eq $cfg.autonomous_execution -or
        $cfg.autonomous_execution.allow_real -ne $false -or
        $cfg.autonomous_execution.auto_promote_real -ne $false) {
        throw 'Real execution and automatic promotion must both be explicitly false.'
    }
    if ($cfg.fast_path -and $cfg.fast_path.allow_real -ne $false) {
        throw 'fast_path.allow_real must be explicitly false.'
    }
    if ($null -eq $cfg.server -or [string]$cfg.server.host -notin @('127.0.0.1', 'localhost')) {
        throw 'API server must bind to loopback only.'
    }
    Assert-NoCredentialValues $cfg
    $port = [int](Get-OptionalProperty $cfg.server 'port')
    if ($port -lt 1 -or $port -gt 65535) { throw 'Configured API server port must be between 1 and 65535.' }
    return [ordered]@{ mode = 'PAPER'; observational_only = $true; allow_real = $false
        auto_promote_real = $false; loopback_only = $true; api_port = $port; credential_values_exported = $false }
}
function Assert-ExistingDataPreserved($Before, $After, [string]$ConfigPath) {
    $dataRoot = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData'
    $afterByPath = @{}
    foreach ($entry in @($After.file_hashes)) { $afterByPath[[string]$entry.path] = $entry }
    foreach ($entry in @($Before.file_hashes)) {
        $sourcePath = [string]$entry.path
        $isPersistentData = $sourcePath.StartsWith($dataRoot + '\', [System.StringComparison]::OrdinalIgnoreCase)
        $isExistingConfig = $sourcePath -ieq $ConfigPath
        if (-not ($isPersistentData -or $isExistingConfig)) { continue }
        if (-not $afterByPath.ContainsKey($sourcePath)) {
            throw "Installer removed existing user data/config file: $sourcePath"
        }
        $afterEntry = $afterByPath[$sourcePath]
        if ([string]$afterEntry.sha256 -ne [string]$entry.sha256 -or [int64]$afterEntry.size -ne [int64]$entry.size) {
            throw "Installer modified existing user data/config file: $sourcePath"
        }
    }
}
function Save-VerifiedBackup($Inventory, [string]$Destination) {
    New-Item -ItemType Directory -Path $Destination -ErrorAction Stop | Out-Null
    $roots = @(
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'),
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData')
    )
    foreach ($root in $roots) {
        if (-not (Test-Path -LiteralPath $root -PathType Container)) { continue }
        $leaf = Split-Path -Leaf $root
        $target = Join-Path $Destination $leaf
        New-Item -ItemType Directory -Path $target | Out-Null
        & robocopy.exe $root $target /E /COPY:DAT /DCOPY:DAT /R:1 /W:1 /XJ /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "Backup copy failed for $root (robocopy $LASTEXITCODE)." }
    }
    $sourceInstall = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'
    $sourceData = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData'
    foreach ($sourceFile in @($Inventory.file_hashes)) {
        $sourcePath = [string]$sourceFile.path
        if ($sourcePath.StartsWith($sourceInstall + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
            $relative = $sourcePath.Substring(($sourceInstall + '\').Length)
            $backupFile = Join-Path (Join-Path $Destination 'VazaoSovereignTrader') $relative
        } elseif ($sourcePath.StartsWith($sourceData + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
            $relative = $sourcePath.Substring(($sourceData + '\').Length)
            $backupFile = Join-Path (Join-Path $Destination 'VazaoSovereignTraderData') $relative
        } else {
            throw "Inventory file is outside the approved backup roots: $sourcePath"
        }
        if (-not (Test-Path -LiteralPath $backupFile -PathType Leaf) -or
            (Get-Item -LiteralPath $backupFile).Length -ne [int64]$sourceFile.size -or
            (Get-Sha256 $backupFile) -ne [string]$sourceFile.sha256) {
            throw "Backup does not match the pre-mutation source inventory: $sourcePath"
        }
    }
    $manifest = @()
    foreach ($f in @(Get-ChildItem -LiteralPath $Destination -File -Recurse -Force)) {
        $manifest += [ordered]@{ relative_path = $f.FullName.Substring($Destination.Length).TrimStart('\')
            size = [int64]$f.Length; sha256 = Get-Sha256 $f.FullName }
    }
    if ($manifest.Count -ne @($Inventory.file_hashes).Count) { throw 'Backup file count does not match source inventory.' }
    $manifestPath = Write-BackupManifest $Destination @($manifest)
    $verify = @(Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json)
    if ($verify.Count -ne $manifest.Count) { throw 'Backup manifest entry count is invalid.' }
    foreach ($entry in $verify) {
        $file = Join-Path $Destination $entry.relative_path
        if (-not (Test-Path -LiteralPath $file -PathType Leaf) -or
            (Get-Sha256 $file) -ne [string]$entry.sha256 -or
            (Get-Item $file).Length -ne [int64]$entry.size) {
            throw "Backup verification failed: $($entry.relative_path)"
        }
    }
    return [ordered]@{ path = $Destination; file_count = $manifest.Count
        manifest_sha256 = Get-Sha256 $manifestPath; verified = $true }
}
$proc = $null
$script:ValidatedEvidenceRoot = $null
try {
    if (-not $Host.UI -or -not $Host.UI.RawUI) { throw 'Interactive console required; unattended invocation is prohibited.' }
    $approval = Read-Host 'Type exactly APPROVE PAPER INSTALL to inventory, back up and install this verified PAPER build'
    Add-Gate 'operator_approval' ($approval -ceq 'APPROVE PAPER INSTALL') 'Explicit interactive approval required.'
    $script:OperatorApproved = $true
    if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) { throw 'Windows is required.' }
    $os = Get-CimInstance Win32_OperatingSystem
    $cs = Get-CimInstance Win32_ComputerSystem
    Add-Gate 'windows_10' ($os.Caption -match 'Windows 10') ([string]$os.Caption)
    Add-Gate 'minimum_ram' ([int64]$cs.TotalPhysicalMemory -ge 2560MB) ("RAM bytes: " + $cs.TotalPhysicalMemory + '; minimum 2.5 GiB for nominal 3 GB PCs.')
    $evidenceFull = [IO.Path]::GetFullPath($EvidenceRoot).TrimEnd('\') + '\'
    foreach ($protectedRoot in @(
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'),
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData')
    )) {
        $protectedFull = [IO.Path]::GetFullPath($protectedRoot).TrimEnd('\') + '\'
        if ($evidenceFull.StartsWith($protectedFull, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw 'Evidence/backup destination must be outside the application and persistent-data roots.'
        }
    }
    Add-Gate 'pinned_baseline_provenance' ($ExpectedBaselineSha.ToLowerInvariant() -eq $PinnedBaselineSha) 'Expected baseline SHA must match the verified main baseline.'
    Add-Gate 'pinned_installer_provenance' ($ExpectedInstallerSha256.ToUpperInvariant() -eq $PinnedInstallerSha256) 'Expected installer SHA-256 must match the CI-pinned installer.'
    $script:ValidatedEvidenceRoot = $EvidenceRoot
    $pre = Get-Inventory
    $script:Evidence.pre_install_inventory = $pre
    Add-Gate 'pre_install_inventory' $true 'Read-only inventory captured; secrets are not exported.'
    Add-Gate 'no_running_vst_processes' (@($pre.processes).Count -eq 0) 'Existing VST writers must be stopped before backup.'
    Add-Gate 'minimum_free_disk' ($pre.hardware.system_drive_free_bytes -ge 2GB) 'At least 2 GiB free required.'
    if (@($pre.startup.scheduled_tasks).Count -or @($pre.startup.services).Count -or @($pre.startup.run_entries).Count -or @($pre.startup.startup_files).Count) {
        throw 'Existing VST autostart/task/service entry detected; preserve and investigate before continuing.'
    }
    New-Item -ItemType Directory -Force -Path $EvidenceRoot | Out-Null
    $stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')
    $backupPath = Join-Path $EvidenceRoot ("backup-" + $stamp)
    if (Test-Path -LiteralPath $backupPath) { throw 'Backup destination already exists; refusing overwrite.' }
    $script:Evidence.backup = Save-VerifiedBackup $pre $backupPath
    Add-Gate 'backup_sha256' $true ("Verified immutable-by-convention backup: " + $backupPath)
    $resolvedInstaller = (Resolve-Path -LiteralPath $InstallerPath -ErrorAction Stop).Path
    if ([IO.Path]::GetFileName($resolvedInstaller) -cne 'VazaoSovereignTrader-Setup-2026.11.1.exe') {
        throw 'Installer filename does not match the pinned release.'
    }
    $actualHash = Get-Sha256 $resolvedInstaller
    Add-Gate 'installer_sha256' ($actualHash -eq $PinnedInstallerSha256 -and $actualHash -eq $ExpectedInstallerSha256.ToUpperInvariant()) 'Exact local installer SHA-256 must match CI provenance.'
    $script:Evidence.installer = [ordered]@{ filename = [IO.Path]::GetFileName($resolvedInstaller)
        sha256 = $actualHash; baseline_sha = $ExpectedBaselineSha.ToLowerInvariant() }
    $continue = Read-Host 'Backup and installer gates passed. Type INSTALL PAPER to launch the interactive installer'
    Add-Gate 'install_confirmation' ($continue -ceq 'INSTALL PAPER') 'Separate confirmation required immediately before installation.'
    $installer = Start-Process -FilePath $resolvedInstaller -PassThru -Wait
    Add-Gate 'installer_exit' ($installer.ExitCode -eq 0) ("Installer exit code: " + $installer.ExitCode)
    $installRoot = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'
    $engine = Join-Path $installRoot 'VazaoSovereignTrader.exe'
    $configPath = Join-Path $installRoot 'config\config.local.json'
    Add-Gate 'installed_engine' (Test-Path -LiteralPath $engine -PathType Leaf) 'Expected per-user engine executable.'
    $script:Evidence.paper_config = Assert-PaperConfig $configPath
    $apiPort = [int]$script:Evidence.paper_config.api_port
    $apiBaseUri = "http://127.0.0.1:$apiPort"
    $cfgForToken = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
    $tokenEnvName = [string]$cfgForToken.server.local_control_token_env
    if ([string]::IsNullOrWhiteSpace($tokenEnvName)) { $tokenEnvName = 'VST_LOCAL_TOKEN' }
    $apiToken = [Environment]::GetEnvironmentVariable($tokenEnvName, 'Process')
    if ([string]::IsNullOrWhiteSpace($apiToken)) { $apiToken = [Environment]::GetEnvironmentVariable($tokenEnvName, 'User') }
    if ([string]::IsNullOrWhiteSpace($apiToken) -or $apiToken.Length -lt 32) { throw 'Configured local API token is missing or shorter than 32 characters.' }
    Add-Gate 'paper_config' $true 'Explicit PAPER, observational-only, no real authority, loopback and no credential values.'
    $post = Get-Inventory
    Assert-ExistingDataPreserved $pre $post $configPath
    Add-Gate 'existing_user_data_preserved' $true 'Pre-existing persistent data and local config retain their pre-install SHA-256.'
    Add-Gate 'no_autostart_after_install' (@($post.startup.scheduled_tasks).Count -eq 0 -and
        @($post.startup.services).Count -eq 0 -and @($post.startup.run_entries).Count -eq 0 -and
        @($post.startup.startup_files).Count -eq 0) 'No VST autostart artifacts.'
    Add-Gate 'no_auto_launch_after_install' (@($post.processes).Count -eq 0) 'Installer did not launch VST automatically.'
    $script:Evidence.post_install_inventory = $post
    $stopScript = Join-Path $installRoot 'scripts\stop_market_data_service.ps1'
    Add-Gate 'stop_helper_available' (Test-Path -LiteralPath $stopScript -PathType Leaf) 'Packaged cooperative market-data stop helper is required for both stop cycles.'
    Assert-PortAvailable $apiPort
    $proc = Start-Process -FilePath $engine -WorkingDirectory $installRoot -PassThru
    $healthUri = "$apiBaseUri/health"
    $ready = $false
    for ($i = 0; $i -lt 60; $i++) {
        $proc.Refresh()
        if ($proc.HasExited) { throw "Engine exited before health check: $($proc.ExitCode)" }
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $healthUri -TimeoutSec 2
            if ($response.StatusCode -eq 200) {
                $healthPayload = $response.Content | ConvertFrom-Json -ErrorAction Stop
                if (Test-HealthPayload $healthPayload) { $ready = $true; break }
            }
        } catch { }
        Start-Sleep -Seconds 1
    }
    Add-Gate 'paper_health' $ready 'Health body confirms service, PAPER mode and engine_running=true.'
    $deadline = (Get-Date).AddMinutes($SessionMinutes)
    $cadencePath = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData\market-data\radar\market_data_health.json'
    $lastCpuByPid = @{}
    foreach ($item in @(Get-VstProcessObjects)) { $lastCpuByPid[[string]$item.Id] = $item.TotalProcessorTime.TotalSeconds }
    $sessionStartedUtc = [DateTime]::UtcNow
    $lastAt = $sessionStartedUtc
    $lastCadenceUtc = $null
    $lastCadenceObservedUtc = $null
    $script:Evidence.cadence_intervals_seconds = @()
    $highPrivateSamples = 0
    $lowRamSamples = 0
    $highCpuSamples = 0
    while ([DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Seconds 10
        $proc.Refresh()
        if ($proc.HasExited) { throw "Engine exited during PAPER session: $($proc.ExitCode)" }
        $now = [DateTime]::UtcNow
        $elapsed = ($now - $lastAt).TotalSeconds
        $totalPrivateBytes = [int64]0
        $totalWorkingSetBytes = [int64]0
        $totalCpuDeltaSeconds = [double]0
        $nextCpuByPid = @{}
        $processObjects = @(Get-VstProcessObjects)
        foreach ($item in $processObjects) {
            $item.Refresh()
            $pidKey = [string]$item.Id
            $totalPrivateBytes += [int64]$item.PrivateMemorySize64
            $totalWorkingSetBytes += [int64]$item.WorkingSet64
            $cpuSeconds = [double]$item.TotalProcessorTime.TotalSeconds
            if ($lastCpuByPid.ContainsKey($pidKey)) { $totalCpuDeltaSeconds += [Math]::Max(0, $cpuSeconds - [double]$lastCpuByPid[$pidKey]) }
            $nextCpuByPid[$pidKey] = $cpuSeconds
        }
        $cpuPct = if ($elapsed -gt 0) { ($totalCpuDeltaSeconds / $elapsed / [Math]::Max(1, $post.hardware.logical_cores)) * 100 } else { 0 }
        $osNow = Get-CimInstance Win32_OperatingSystem
        $cadenceUtc = $null
        $cadenceInterval = $null
        if (Test-Path -LiteralPath $cadencePath) {
            $cadenceUtc = (Get-Item -LiteralPath $cadencePath).LastWriteTimeUtc
            if ($cadenceUtc -ge $sessionStartedUtc) { $lastCadenceObservedUtc = $cadenceUtc }
            if ($null -ne $lastCadenceUtc -and $cadenceUtc -gt $lastCadenceUtc -and $cadenceUtc -ge $sessionStartedUtc) {
                $cadenceInterval = ($cadenceUtc - $lastCadenceUtc).TotalSeconds
                $script:Evidence.cadence_intervals_seconds += [Math]::Round($cadenceInterval, 3)
            }
            $lastCadenceUtc = $cadenceUtc
        }
        $sample = [ordered]@{ timestamp_utc = $now.ToString('o')
            vst_process_count = $processObjects.Count
            private_bytes = $totalPrivateBytes
            working_set_bytes = $totalWorkingSetBytes
            cpu_pct_machine = [Math]::Round($cpuPct, 2)
            available_ram_bytes = [int64]$osNow.FreePhysicalMemory * 1024
            cadence_file_last_write_utc = if ($cadenceUtc) { $cadenceUtc.ToString('o') } else { $null }
            cadence_interval_seconds = $cadenceInterval }
        $script:Evidence.samples += $sample
        $highPrivateSamples = if ($sample.private_bytes -gt 900MB) { $highPrivateSamples + 1 } else { 0 }
        $lowRamSamples = if ($sample.available_ram_bytes -lt 300MB) { $lowRamSamples + 1 } else { 0 }
        $highCpuSamples = if ($sample.cpu_pct_machine -gt 70) { $highCpuSamples + 1 } else { 0 }
        if ($highPrivateSamples -ge 30 -or $lowRamSamples -ge 6 -or $highCpuSamples -ge 6) {
            throw 'Sustained hard resource ceiling exceeded; initiating fail-closed stop.'
        }
        $lastCpuByPid = $nextCpuByPid; $lastAt = $now
    }
    $script:Evidence.stop_api_requested = $false
    try { $script:Evidence.stop_api_requested = Invoke-AuthenticatedEngineStop $apiBaseUri $apiToken }
    catch { $script:Evidence.stop_api_error = $_.Exception.GetType().Name }
    if (Test-Path -LiteralPath $stopScript) {
        & (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -ExecutionPolicy Bypass -File $stopScript
        if ($LASTEXITCODE -ne 0) { throw 'Graceful market-data stop helper failed.' }
    }
    if ($proc -and -not $proc.HasExited) {
        $closed = $proc.CloseMainWindow()
        if (-not $closed -or -not $proc.WaitForExit(30000)) { throw 'Engine did not stop cooperatively after authenticated API stop; no force-kill is permitted.' }
    }
    Add-Gate 'authenticated_stop_api' ([bool]$script:Evidence.stop_api_requested) 'Authenticated POST /stop must confirm success.'
    $remainingAfterStop = @(Get-VstProcesses)
    Add-Gate 'graceful_stop' ($proc.HasExited -and $remainingAfterStop.Count -eq 0) 'Engine and all named VST worker processes exited after controlled session.'
    $sortedCadence = @($script:Evidence.cadence_intervals_seconds | Sort-Object)
    if ($sortedCadence.Count -gt 0) {
        $medianIndex = [int][Math]::Floor(($sortedCadence.Count - 1) / 2)
        $p95Index = [Math]::Max(0, [int][Math]::Ceiling($sortedCadence.Count * 0.95) - 1)
        $script:Evidence.cadence_summary = [ordered]@{ samples = $sortedCadence.Count
            median_seconds = $sortedCadence[$medianIndex]
            p95_seconds = $sortedCadence[$p95Index]
            worst_seconds = $sortedCadence[$sortedCadence.Count - 1] }
    } else {
        $script:Evidence.cadence_summary = [ordered]@{ samples = 0; status = 'NO_CADENCE_UPDATES_OBSERVED' }
    }
    $cadenceAssessment = Get-CadenceAssessment @($script:Evidence.cadence_intervals_seconds) $sessionStartedUtc $lastCadenceObservedUtc ([DateTime]::UtcNow) 30 3
    $script:Evidence.cadence_assessment = $cadenceAssessment
    Add-Gate 'cadence_observed' ([bool]$cadenceAssessment.passed) 'Requires three advancing intervals, an update during this session, and final mtime age <=30 seconds.'
    Assert-PortAvailable $apiPort
    $proc = Start-Process -FilePath $engine -WorkingDirectory $installRoot -PassThru
    $restartReady = $false
    for ($i = 0; $i -lt 60; $i++) {
        $proc.Refresh()
        if ($proc.HasExited) { throw 'Engine exited during controlled restart.' }
        try {
            $restartResponse = Invoke-WebRequest -UseBasicParsing -Uri $healthUri -TimeoutSec 2
            if ($restartResponse.StatusCode -eq 200) {
                $restartPayload = $restartResponse.Content | ConvertFrom-Json -ErrorAction Stop
                if (Test-HealthPayload $restartPayload) { $restartReady = $true; break }
            }
        } catch { }
        Start-Sleep -Seconds 1
    }
    Add-Gate 'manual_restart_health' $restartReady 'Restart health body confirms service, PAPER mode and engine_running=true.'
    $script:Evidence.restart_stop_api_requested = $false
    try { $script:Evidence.restart_stop_api_requested = Invoke-AuthenticatedEngineStop $apiBaseUri $apiToken }
    catch { $script:Evidence.restart_stop_api_error = $_.Exception.GetType().Name }
    if (Test-Path -LiteralPath $stopScript) {
        & (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -ExecutionPolicy Bypass -File $stopScript
        if ($LASTEXITCODE -ne 0) { throw 'Restart market-data stop helper failed.' }
    }
    if ($proc -and -not $proc.HasExited) {
        $closed = $proc.CloseMainWindow()
        if (-not $closed -or -not $proc.WaitForExit(30000)) { throw 'Restarted engine did not stop cooperatively; no force-kill is permitted.' }
    }
    Add-Gate 'restart_authenticated_stop_api' ([bool]$script:Evidence.restart_stop_api_requested) 'Authenticated POST /stop must confirm success after restart.'
    $remainingAfterRestart = @(Get-VstProcesses)
    Add-Gate 'restart_stop' ($proc.HasExited -and $remainingAfterRestart.Count -eq 0) 'Restarted engine and all named VST worker processes exited cooperatively.'
    $script:Evidence.reboot_check = 'NOT_PERFORMED_BY_AUTOMATION_NO_AUTOSTART; operator must reboot manually and verify no VST process starts.'
    $script:Evidence.result = 'PASS_WITH_REBOOT_CHECK_PENDING'
}
catch {
    if ($proc -and -not $proc.HasExited) {
        try {
            if ($apiBaseUri -and $apiToken) { try { [void](Invoke-AuthenticatedEngineStop $apiBaseUri $apiToken) } catch { } }
            $stopScriptOnFailure = Join-Path (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader') 'scripts\stop_market_data_service.ps1'
            if (Test-Path -LiteralPath $stopScriptOnFailure) {
                & (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -ExecutionPolicy Bypass -File $stopScriptOnFailure
            }
            if (-not $proc.HasExited) {
                $closed = $proc.CloseMainWindow()
                if ($closed) { [void]$proc.WaitForExit(30000) }
            }
        } catch { }
    }
    $script:Evidence.failure = $_.Exception.Message
    $script:Evidence.result = 'FAIL'
    Write-Error ("Acceptance stopped fail-closed: " + $_.Exception.Message)
}
finally {
    if ($script:OperatorApproved) {
        $script:Evidence.finished_utc = [DateTime]::UtcNow.ToString('o')
        $reportRoot = $script:ValidatedEvidenceRoot
        if ([string]::IsNullOrWhiteSpace([string]$reportRoot)) {
            $reportRoot = Join-Path $env:USERPROFILE 'Documents\VST-PAPER-Acceptance'
        }
        if (-not (Test-Path -LiteralPath $reportRoot)) {
            New-Item -ItemType Directory -Force -Path $reportRoot | Out-Null
        }
        $report = Join-Path $reportRoot ("paper-acceptance-" + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + '.json')
        $script:Evidence | ConvertTo-Json -Depth 15 | Set-Content -LiteralPath $report -Encoding UTF8
        Write-Host ("Evidence: " + $report)
        Write-Host ("RESULT: " + $script:Evidence.result)
    }
}
if ($script:Evidence.result -ne 'PASS' -and $script:Evidence.result -ne 'PASS_WITH_REBOOT_CHECK_PENDING') { exit 1 }
 -and
                $null -ne $value -and -not ($value -is [bool]) -and -not [string]::IsNullOrWhiteSpace([string]$value)) {
                throw "Credential-like config value is forbidden at $childPath."
            }
            Assert-NoCredentialValues $value $childPath
        }
        return
    }
    if ($Node -is [System.Management.Automation.PSCustomObject]) {
        foreach ($property in $Node.PSObject.Properties) {
            $name = [string]$property.Name; $value = $property.Value; $childPath = "$Path.$name"
            if ($name -match '(?i)(api.?key|secret|passphrase|token|password)' -and $name -notmatch '(?i)_env
    if ($null -eq $Object) { return $null }
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}
function Assert-PaperConfig([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { throw "Missing local config: $Path" }
    $cfg = Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -ErrorAction Stop
    if ([string]$cfg.mode -ne 'PAPER') { throw 'Config mode must be explicitly PAPER.' }
    if ($null -eq $cfg.radar -or $cfg.radar.observational_only -ne $true) {
        throw 'radar.observational_only must be explicitly true.'
    }
    if ($null -eq $cfg.autonomous_execution -or
        $cfg.autonomous_execution.allow_real -ne $false -or
        $cfg.autonomous_execution.auto_promote_real -ne $false) {
        throw 'Real execution and automatic promotion must both be explicitly false.'
    }
    if ($cfg.fast_path -and $cfg.fast_path.allow_real -ne $false) {
        throw 'fast_path.allow_real must be explicitly false.'
    }
    if ($null -eq $cfg.server -or [string]$cfg.server.host -notin @('127.0.0.1', 'localhost')) {
        throw 'API server must bind to loopback only.'
    }
    foreach ($section in @((Get-OptionalProperty $cfg 'exchanges'), (Get-OptionalProperty $cfg 'exchange'), (Get-OptionalProperty $cfg 'credentials'))) {
        if ($null -ne $section) {
            foreach ($property in $section.PSObject.Properties) {
                if ($property.Name -match 'api.?key|secret|passphrase|token' -and
                    -not [string]::IsNullOrWhiteSpace([string]$property.Value)) {
                    throw 'Exchange credential material is forbidden in this PAPER acceptance config.'
                }
            }
        }
    }
    return [ordered]@{ mode = 'PAPER'; observational_only = $true
        allow_real = $false; auto_promote_real = $false
        loopback_only = $true; credential_values_exported = $false }
}
function Assert-ExistingDataPreserved($Before, $After, [string]$ConfigPath) {
    $dataRoot = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData'
    $afterByPath = @{}
    foreach ($entry in @($After.file_hashes)) { $afterByPath[[string]$entry.path] = $entry }
    foreach ($entry in @($Before.file_hashes)) {
        $sourcePath = [string]$entry.path
        $isPersistentData = $sourcePath.StartsWith($dataRoot + '\', [System.StringComparison]::OrdinalIgnoreCase)
        $isExistingConfig = $sourcePath -ieq $ConfigPath
        if (-not ($isPersistentData -or $isExistingConfig)) { continue }
        if (-not $afterByPath.ContainsKey($sourcePath)) {
            throw "Installer removed existing user data/config file: $sourcePath"
        }
        $afterEntry = $afterByPath[$sourcePath]
        if ([string]$afterEntry.sha256 -ne [string]$entry.sha256 -or [int64]$afterEntry.size -ne [int64]$entry.size) {
            throw "Installer modified existing user data/config file: $sourcePath"
        }
    }
}
function Save-VerifiedBackup($Inventory, [string]$Destination) {
    New-Item -ItemType Directory -Path $Destination -ErrorAction Stop | Out-Null
    $roots = @(
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'),
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData')
    )
    foreach ($root in $roots) {
        if (-not (Test-Path -LiteralPath $root -PathType Container)) { continue }
        $leaf = Split-Path -Leaf $root
        $target = Join-Path $Destination $leaf
        New-Item -ItemType Directory -Path $target | Out-Null
        & robocopy.exe $root $target /E /COPY:DAT /DCOPY:DAT /R:1 /W:1 /XJ /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "Backup copy failed for $root (robocopy $LASTEXITCODE)." }
    }
    $sourceInstall = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'
    $sourceData = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData'
    foreach ($sourceFile in @($Inventory.file_hashes)) {
        $sourcePath = [string]$sourceFile.path
        if ($sourcePath.StartsWith($sourceInstall + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
            $relative = $sourcePath.Substring(($sourceInstall + '\').Length)
            $backupFile = Join-Path (Join-Path $Destination 'VazaoSovereignTrader') $relative
        } elseif ($sourcePath.StartsWith($sourceData + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
            $relative = $sourcePath.Substring(($sourceData + '\').Length)
            $backupFile = Join-Path (Join-Path $Destination 'VazaoSovereignTraderData') $relative
        } else {
            throw "Inventory file is outside the approved backup roots: $sourcePath"
        }
        if (-not (Test-Path -LiteralPath $backupFile -PathType Leaf) -or
            (Get-Item -LiteralPath $backupFile).Length -ne [int64]$sourceFile.size -or
            (Get-Sha256 $backupFile) -ne [string]$sourceFile.sha256) {
            throw "Backup does not match the pre-mutation source inventory: $sourcePath"
        }
    }
    $manifest = @()
    foreach ($f in @(Get-ChildItem -LiteralPath $Destination -File -Recurse -Force)) {
        $manifest += [ordered]@{ relative_path = $f.FullName.Substring($Destination.Length).TrimStart('\')
            size = [int64]$f.Length; sha256 = Get-Sha256 $f.FullName }
    }
    if ($manifest.Count -eq 0 -and ($Inventory.file_hashes.Count -gt 0)) {
        throw 'Backup is empty although source data exists.'
    }
    $manifestPath = Join-Path $Destination 'SHA256-MANIFEST.json'
    $manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
    $verify = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    foreach ($entry in $verify) {
        $file = Join-Path $Destination $entry.relative_path
        if (-not (Test-Path -LiteralPath $file -PathType Leaf) -or
            (Get-Sha256 $file) -ne [string]$entry.sha256 -or
            (Get-Item $file).Length -ne [int64]$entry.size) {
            throw "Backup verification failed: $($entry.relative_path)"
        }
    }
    return [ordered]@{ path = $Destination; file_count = $manifest.Count
        manifest_sha256 = Get-Sha256 $manifestPath; verified = $true }
}
$proc = $null
$script:ValidatedEvidenceRoot = $null
try {
    if (-not $Host.UI -or -not $Host.UI.RawUI) { throw 'Interactive console required; unattended invocation is prohibited.' }
    $approval = Read-Host 'Type exactly APPROVE PAPER INSTALL to inventory, back up and install this verified PAPER build'
    Add-Gate 'operator_approval' ($approval -ceq 'APPROVE PAPER INSTALL') 'Explicit interactive approval required.'
    if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) { throw 'Windows is required.' }
    $os = Get-CimInstance Win32_OperatingSystem
    $cs = Get-CimInstance Win32_ComputerSystem
    Add-Gate 'windows_10' ($os.Caption -match 'Windows 10') ([string]$os.Caption)
    Add-Gate 'minimum_ram' ([int64]$cs.TotalPhysicalMemory -ge 3GB) ("RAM bytes: " + $cs.TotalPhysicalMemory)
    $evidenceFull = [IO.Path]::GetFullPath($EvidenceRoot).TrimEnd('\') + '\'
    foreach ($protectedRoot in @(
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'),
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData')
    )) {
        $protectedFull = [IO.Path]::GetFullPath($protectedRoot).TrimEnd('\') + '\'
        if ($evidenceFull.StartsWith($protectedFull, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw 'Evidence/backup destination must be outside the application and persistent-data roots.'
        }
    }
    Add-Gate 'pinned_baseline_provenance' ($ExpectedBaselineSha.ToLowerInvariant() -eq $PinnedBaselineSha) 'Expected baseline SHA must match the verified main baseline.'
    Add-Gate 'pinned_installer_provenance' ($ExpectedInstallerSha256.ToUpperInvariant() -eq $PinnedInstallerSha256) 'Expected installer SHA-256 must match the CI-pinned installer.'
    $script:ValidatedEvidenceRoot = $EvidenceRoot
    $pre = Get-Inventory
    $script:Evidence.pre_install_inventory = $pre
    Add-Gate 'pre_install_inventory' $true 'Read-only inventory captured; secrets are not exported.'
    Add-Gate 'no_running_vst_processes' (@($pre.processes).Count -eq 0) 'Existing VST writers must be stopped before backup.'
    Add-Gate 'minimum_free_disk' ($pre.hardware.system_drive_free_bytes -ge 2GB) 'At least 2 GiB free required.'
    if (@($pre.startup.scheduled_tasks).Count -or @($pre.startup.services).Count -or @($pre.startup.run_entries).Count -or @($pre.startup.startup_files).Count) {
        throw 'Existing VST autostart/task/service entry detected; preserve and investigate before continuing.'
    }
    New-Item -ItemType Directory -Force -Path $EvidenceRoot | Out-Null
    $stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')
    $backupPath = Join-Path $EvidenceRoot ("backup-" + $stamp)
    if (Test-Path -LiteralPath $backupPath) { throw 'Backup destination already exists; refusing overwrite.' }
    $script:Evidence.backup = Save-VerifiedBackup $pre $backupPath
    Add-Gate 'backup_sha256' $true ("Verified immutable-by-convention backup: " + $backupPath)
    $resolvedInstaller = (Resolve-Path -LiteralPath $InstallerPath -ErrorAction Stop).Path
    if ([IO.Path]::GetFileName($resolvedInstaller) -cne 'VazaoSovereignTrader-Setup-2026.11.1.exe') {
        throw 'Installer filename does not match the pinned release.'
    }
    $actualHash = Get-Sha256 $resolvedInstaller
    Add-Gate 'installer_sha256' ($actualHash -eq $PinnedInstallerSha256 -and $actualHash -eq $ExpectedInstallerSha256.ToUpperInvariant()) 'Exact local installer SHA-256 must match CI provenance.'
    $script:Evidence.installer = [ordered]@{ filename = [IO.Path]::GetFileName($resolvedInstaller)
        sha256 = $actualHash; baseline_sha = $ExpectedBaselineSha.ToLowerInvariant() }
    $continue = Read-Host 'Backup and installer gates passed. Type INSTALL PAPER to launch the interactive installer'
    Add-Gate 'install_confirmation' ($continue -ceq 'INSTALL PAPER') 'Separate confirmation required immediately before installation.'
    $installer = Start-Process -FilePath $resolvedInstaller -PassThru -Wait
    Add-Gate 'installer_exit' ($installer.ExitCode -eq 0) ("Installer exit code: " + $installer.ExitCode)
    $installRoot = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'
    $engine = Join-Path $installRoot 'VazaoSovereignTrader.exe'
    $configPath = Join-Path $installRoot 'config\config.local.json'
    Add-Gate 'installed_engine' (Test-Path -LiteralPath $engine -PathType Leaf) 'Expected per-user engine executable.'
    $script:Evidence.paper_config = Assert-PaperConfig $configPath
    Add-Gate 'paper_config' $true 'Explicit PAPER, observational-only, no real authority, loopback and no credential values.'
    $post = Get-Inventory
    Assert-ExistingDataPreserved $pre $post $configPath
    Add-Gate 'existing_user_data_preserved' $true 'Pre-existing persistent data and local config retain their pre-install SHA-256.'
    Add-Gate 'no_autostart_after_install' (@($post.startup.scheduled_tasks).Count -eq 0 -and
        @($post.startup.services).Count -eq 0 -and @($post.startup.run_entries).Count -eq 0 -and
        @($post.startup.startup_files).Count -eq 0) 'No VST autostart artifacts.'
    Add-Gate 'no_auto_launch_after_install' (@($post.processes).Count -eq 0) 'Installer did not launch VST automatically.'
    $script:Evidence.post_install_inventory = $post
    $proc = Start-Process -FilePath $engine -WorkingDirectory $installRoot -PassThru
    $healthUri = 'http://127.0.0.1:8765/health'
    $ready = $false
    for ($i = 0; $i -lt 60; $i++) {
        $proc.Refresh()
        if ($proc.HasExited) { throw "Engine exited before health check: $($proc.ExitCode)" }
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $healthUri -TimeoutSec 2
            if ($response.StatusCode -eq 200) { $ready = $true; break }
        } catch { }
        Start-Sleep -Seconds 1
    }
    Add-Gate 'paper_health' $ready 'Loopback health endpoint returned HTTP 200 while explicit PAPER config was verified.'
    $deadline = (Get-Date).AddMinutes($SessionMinutes)
    $cadencePath = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData\market-data\radar\market_data_health.json'
    $lastCpuByPid = @{}
    foreach ($item in @(Get-VstProcessObjects)) { $lastCpuByPid[[string]$item.Id] = $item.TotalProcessorTime.TotalSeconds }
    $lastAt = [DateTime]::UtcNow
    $lastCadenceUtc = $null
    $script:Evidence.cadence_intervals_seconds = @()
    $highPrivateSamples = 0
    $lowRamSamples = 0
    $highCpuSamples = 0
    while ([DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Seconds 10
        $proc.Refresh()
        if ($proc.HasExited) { throw "Engine exited during PAPER session: $($proc.ExitCode)" }
        $now = [DateTime]::UtcNow
        $elapsed = ($now - $lastAt).TotalSeconds
        $totalPrivateBytes = [int64]0
        $totalWorkingSetBytes = [int64]0
        $totalCpuDeltaSeconds = [double]0
        $nextCpuByPid = @{}
        $processObjects = @(Get-VstProcessObjects)
        foreach ($item in $processObjects) {
            $item.Refresh()
            $pidKey = [string]$item.Id
            $totalPrivateBytes += [int64]$item.PrivateMemorySize64
            $totalWorkingSetBytes += [int64]$item.WorkingSet64
            $cpuSeconds = [double]$item.TotalProcessorTime.TotalSeconds
            if ($lastCpuByPid.ContainsKey($pidKey)) { $totalCpuDeltaSeconds += [Math]::Max(0, $cpuSeconds - [double]$lastCpuByPid[$pidKey]) }
            $nextCpuByPid[$pidKey] = $cpuSeconds
        }
        $cpuPct = if ($elapsed -gt 0) { ($totalCpuDeltaSeconds / $elapsed / [Math]::Max(1, $post.hardware.logical_cores)) * 100 } else { 0 }
        $osNow = Get-CimInstance Win32_OperatingSystem
        $cadenceUtc = $null
        $cadenceInterval = $null
        if (Test-Path -LiteralPath $cadencePath) {
            $cadenceUtc = (Get-Item -LiteralPath $cadencePath).LastWriteTimeUtc
            if ($null -ne $lastCadenceUtc -and $cadenceUtc -gt $lastCadenceUtc) {
                $cadenceInterval = ($cadenceUtc - $lastCadenceUtc).TotalSeconds
                $script:Evidence.cadence_intervals_seconds += [Math]::Round($cadenceInterval, 3)
            }
            $lastCadenceUtc = $cadenceUtc
        }
        $sample = [ordered]@{ timestamp_utc = $now.ToString('o')
            vst_process_count = $processObjects.Count
            private_bytes = $totalPrivateBytes
            working_set_bytes = $totalWorkingSetBytes
            cpu_pct_machine = [Math]::Round($cpuPct, 2)
            available_ram_bytes = [int64]$osNow.FreePhysicalMemory * 1024
            cadence_file_last_write_utc = if ($cadenceUtc) { $cadenceUtc.ToString('o') } else { $null }
            cadence_interval_seconds = $cadenceInterval }
        $script:Evidence.samples += $sample
        $highPrivateSamples = if ($sample.private_bytes -gt 900MB) { $highPrivateSamples + 1 } else { 0 }
        $lowRamSamples = if ($sample.available_ram_bytes -lt 300MB) { $lowRamSamples + 1 } else { 0 }
        $highCpuSamples = if ($sample.cpu_pct_machine -gt 70) { $highCpuSamples + 1 } else { 0 }
        if ($highPrivateSamples -ge 30 -or $lowRamSamples -ge 6 -or $highCpuSamples -ge 6) {
            throw 'Sustained hard resource ceiling exceeded; initiating fail-closed stop.'
        }
        $lastCpuByPid = $nextCpuByPid; $lastAt = $now
    }
    $stopScript = Join-Path $installRoot 'scripts\stop_market_data_service.ps1'
    if (Test-Path -LiteralPath $stopScript) {
        & (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -ExecutionPolicy Bypass -File $stopScript
        if ($LASTEXITCODE -ne 0) { throw 'Graceful market-data stop helper failed.' }
    }
    if ($proc -and -not $proc.HasExited) {
        $proc.CloseMainWindow() | Out-Null
        if (-not $proc.WaitForExit(30000)) { throw 'Engine did not stop cooperatively; do not kill or uninstall it.' }
    }
    $remainingAfterStop = @(Get-VstProcesses)
    Add-Gate 'graceful_stop' ($proc.HasExited -and $remainingAfterStop.Count -eq 0) 'Engine and all named VST worker processes exited after controlled session.'
    $sortedCadence = @($script:Evidence.cadence_intervals_seconds | Sort-Object)
    if ($sortedCadence.Count -gt 0) {
        $medianIndex = [int][Math]::Floor(($sortedCadence.Count - 1) / 2)
        $p95Index = [Math]::Max(0, [int][Math]::Ceiling($sortedCadence.Count * 0.95) - 1)
        $script:Evidence.cadence_summary = [ordered]@{ samples = $sortedCadence.Count
            median_seconds = $sortedCadence[$medianIndex]
            p95_seconds = $sortedCadence[$p95Index]
            worst_seconds = $sortedCadence[$sortedCadence.Count - 1] }
    } else {
        $script:Evidence.cadence_summary = [ordered]@{ samples = 0; status = 'NO_CADENCE_UPDATES_OBSERVED' }
    }
    Add-Gate 'cadence_observed' ($sortedCadence.Count -gt 0) 'At least one advancing local market-data health timestamp was observed.'
    $proc = Start-Process -FilePath $engine -WorkingDirectory $installRoot -PassThru
    $restartReady = $false
    for ($i = 0; $i -lt 60; $i++) {
        $proc.Refresh()
        if ($proc.HasExited) { throw 'Engine exited during controlled restart.' }
        try {
            $restartResponse = Invoke-WebRequest -UseBasicParsing -Uri $healthUri -TimeoutSec 2
            if ($restartResponse.StatusCode -eq 200) { $restartReady = $true; break }
        } catch { }
        Start-Sleep -Seconds 1
    }
    Add-Gate 'manual_restart_health' $restartReady 'A second explicit PAPER start returned HTTP 200.'
    if ($proc -and -not $proc.HasExited) {
        $proc.CloseMainWindow() | Out-Null
        if (-not $proc.WaitForExit(30000)) { throw 'Restarted engine did not stop cooperatively.' }
    }
    $remainingAfterRestart = @(Get-VstProcesses)
    Add-Gate 'restart_stop' ($proc.HasExited -and $remainingAfterRestart.Count -eq 0) 'Restarted engine and all named VST worker processes exited cooperatively.'
    $script:Evidence.reboot_check = 'NOT_PERFORMED_BY_AUTOMATION_NO_AUTOSTART; operator must reboot manually and verify no VST process starts.'
    $script:Evidence.result = 'PASS_WITH_REBOOT_CHECK_PENDING'
}
catch {
    if ($proc -and -not $proc.HasExited) {
        try {
            $stopScriptOnFailure = Join-Path (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader') 'scripts\stop_market_data_service.ps1'
            if (Test-Path -LiteralPath $stopScriptOnFailure) {
                & (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -ExecutionPolicy Bypass -File $stopScriptOnFailure
            }
            $proc.CloseMainWindow() | Out-Null
            [void]$proc.WaitForExit(30000)
        } catch { }
    }
    $script:Evidence.failure = $_.Exception.Message
    $script:Evidence.result = 'FAIL'
    Write-Error ("Acceptance stopped fail-closed: " + $_.Exception.Message)
}
finally {
    $script:Evidence.finished_utc = [DateTime]::UtcNow.ToString('o')
    $reportRoot = $script:ValidatedEvidenceRoot
    if ([string]::IsNullOrWhiteSpace([string]$reportRoot)) {
        $reportRoot = Join-Path $env:USERPROFILE 'Documents\VST-PAPER-Acceptance'
    }
    if (-not (Test-Path -LiteralPath $reportRoot)) {
        New-Item -ItemType Directory -Force -Path $reportRoot | Out-Null
    }
    $report = Join-Path $reportRoot ("paper-acceptance-" + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + '.json')
    $script:Evidence | ConvertTo-Json -Depth 15 | Set-Content -LiteralPath $report -Encoding UTF8
    Write-Host ("Evidence: " + $report)
    Write-Host ("RESULT: " + $script:Evidence.result)
}
if ($script:Evidence.result -ne 'PASS' -and $script:Evidence.result -ne 'PASS_WITH_REBOOT_CHECK_PENDING') { exit 1 }
 -and
                $null -ne $value -and -not ($value -is [bool]) -and -not [string]::IsNullOrWhiteSpace([string]$value)) {
                throw "Credential-like config value is forbidden at $childPath."
            }
            Assert-NoCredentialValues $value $childPath
        }
        return
    }
    if (($Node -is [System.Collections.IEnumerable]) -and -not ($Node -is [string])) {
        $index = 0; foreach ($item in $Node) { Assert-NoCredentialValues $item "$Path[$index]"; $index++ }
    }
}
function Assert-PortAvailable([int]$Port) {
    $listener = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, $Port)
    try { $listener.Start() } catch { throw "Configured loopback port $Port is occupied; refusing engine launch." }
    finally { if ($listener) { $listener.Stop() } }
}
function Write-BackupManifest([string]$Destination, [object[]]$Manifest) {
    $manifestPath = Join-Path $Destination 'SHA256-MANIFEST.json'
    if (@($Manifest).Count -eq 0) { '[]' | Set-Content -LiteralPath $manifestPath -Encoding UTF8 }
    else { ConvertTo-Json -InputObject @($Manifest) -Depth 6 | Set-Content -LiteralPath $manifestPath -Encoding UTF8 }
    return $manifestPath
}
function Get-CadenceAssessment([object[]]$Intervals, [DateTime]$SessionStartedUtc, [DateTime]$LastWriteUtc, [DateTime]$NowUtc, [int]$MaxAgeSeconds = 30, [int]$MinimumIntervals = 3) {
    $valid = @($Intervals | Where-Object { [double]$_ -gt 0 })
    $age = ($NowUtc - $LastWriteUtc).TotalSeconds
    return [ordered]@{ passed = ($valid.Count -ge $MinimumIntervals -and $LastWriteUtc -ge $SessionStartedUtc -and $age -ge 0 -and $age -le $MaxAgeSeconds); interval_count = $valid.Count; final_age_seconds = [Math]::Round($age,3); minimum_intervals = $MinimumIntervals; maximum_final_age_seconds = $MaxAgeSeconds }
}
function Invoke-AuthenticatedEngineStop([string]$BaseUri, [string]$Token) {
    if ([string]::IsNullOrWhiteSpace($Token)) { throw 'Local VST API token unavailable.' }
    $response = Invoke-RestMethod -Method Post -Uri ($BaseUri.TrimEnd('/') + '/stop') -Headers @{ 'X-Token' = $Token } -TimeoutSec 10
    if ($null -eq $response -or $response.ok -ne $true) { throw 'Authenticated /stop API did not confirm success.' }
    return $true
}
function Get-OptionalProperty($Object, [string]$Name) {
    if ($null -eq $Object) { return $null }
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}
function Assert-PaperConfig([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { throw "Missing local config: $Path" }
    $cfg = Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -ErrorAction Stop
    if ([string]$cfg.mode -ne 'PAPER') { throw 'Config mode must be explicitly PAPER.' }
    if ($null -eq $cfg.radar -or $cfg.radar.observational_only -ne $true) {
        throw 'radar.observational_only must be explicitly true.'
    }
    if ($null -eq $cfg.autonomous_execution -or
        $cfg.autonomous_execution.allow_real -ne $false -or
        $cfg.autonomous_execution.auto_promote_real -ne $false) {
        throw 'Real execution and automatic promotion must both be explicitly false.'
    }
    if ($cfg.fast_path -and $cfg.fast_path.allow_real -ne $false) {
        throw 'fast_path.allow_real must be explicitly false.'
    }
    if ($null -eq $cfg.server -or [string]$cfg.server.host -notin @('127.0.0.1', 'localhost')) {
        throw 'API server must bind to loopback only.'
    }
    foreach ($section in @((Get-OptionalProperty $cfg 'exchanges'), (Get-OptionalProperty $cfg 'exchange'), (Get-OptionalProperty $cfg 'credentials'))) {
        if ($null -ne $section) {
            foreach ($property in $section.PSObject.Properties) {
                if ($property.Name -match 'api.?key|secret|passphrase|token' -and
                    -not [string]::IsNullOrWhiteSpace([string]$property.Value)) {
                    throw 'Exchange credential material is forbidden in this PAPER acceptance config.'
                }
            }
        }
    }
    return [ordered]@{ mode = 'PAPER'; observational_only = $true
        allow_real = $false; auto_promote_real = $false
        loopback_only = $true; credential_values_exported = $false }
}
function Assert-ExistingDataPreserved($Before, $After, [string]$ConfigPath) {
    $dataRoot = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData'
    $afterByPath = @{}
    foreach ($entry in @($After.file_hashes)) { $afterByPath[[string]$entry.path] = $entry }
    foreach ($entry in @($Before.file_hashes)) {
        $sourcePath = [string]$entry.path
        $isPersistentData = $sourcePath.StartsWith($dataRoot + '\', [System.StringComparison]::OrdinalIgnoreCase)
        $isExistingConfig = $sourcePath -ieq $ConfigPath
        if (-not ($isPersistentData -or $isExistingConfig)) { continue }
        if (-not $afterByPath.ContainsKey($sourcePath)) {
            throw "Installer removed existing user data/config file: $sourcePath"
        }
        $afterEntry = $afterByPath[$sourcePath]
        if ([string]$afterEntry.sha256 -ne [string]$entry.sha256 -or [int64]$afterEntry.size -ne [int64]$entry.size) {
            throw "Installer modified existing user data/config file: $sourcePath"
        }
    }
}
function Save-VerifiedBackup($Inventory, [string]$Destination) {
    New-Item -ItemType Directory -Path $Destination -ErrorAction Stop | Out-Null
    $roots = @(
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'),
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData')
    )
    foreach ($root in $roots) {
        if (-not (Test-Path -LiteralPath $root -PathType Container)) { continue }
        $leaf = Split-Path -Leaf $root
        $target = Join-Path $Destination $leaf
        New-Item -ItemType Directory -Path $target | Out-Null
        & robocopy.exe $root $target /E /COPY:DAT /DCOPY:DAT /R:1 /W:1 /XJ /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "Backup copy failed for $root (robocopy $LASTEXITCODE)." }
    }
    $sourceInstall = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'
    $sourceData = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData'
    foreach ($sourceFile in @($Inventory.file_hashes)) {
        $sourcePath = [string]$sourceFile.path
        if ($sourcePath.StartsWith($sourceInstall + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
            $relative = $sourcePath.Substring(($sourceInstall + '\').Length)
            $backupFile = Join-Path (Join-Path $Destination 'VazaoSovereignTrader') $relative
        } elseif ($sourcePath.StartsWith($sourceData + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
            $relative = $sourcePath.Substring(($sourceData + '\').Length)
            $backupFile = Join-Path (Join-Path $Destination 'VazaoSovereignTraderData') $relative
        } else {
            throw "Inventory file is outside the approved backup roots: $sourcePath"
        }
        if (-not (Test-Path -LiteralPath $backupFile -PathType Leaf) -or
            (Get-Item -LiteralPath $backupFile).Length -ne [int64]$sourceFile.size -or
            (Get-Sha256 $backupFile) -ne [string]$sourceFile.sha256) {
            throw "Backup does not match the pre-mutation source inventory: $sourcePath"
        }
    }
    $manifest = @()
    foreach ($f in @(Get-ChildItem -LiteralPath $Destination -File -Recurse -Force)) {
        $manifest += [ordered]@{ relative_path = $f.FullName.Substring($Destination.Length).TrimStart('\')
            size = [int64]$f.Length; sha256 = Get-Sha256 $f.FullName }
    }
    if ($manifest.Count -eq 0 -and ($Inventory.file_hashes.Count -gt 0)) {
        throw 'Backup is empty although source data exists.'
    }
    $manifestPath = Join-Path $Destination 'SHA256-MANIFEST.json'
    $manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
    $verify = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    foreach ($entry in $verify) {
        $file = Join-Path $Destination $entry.relative_path
        if (-not (Test-Path -LiteralPath $file -PathType Leaf) -or
            (Get-Sha256 $file) -ne [string]$entry.sha256 -or
            (Get-Item $file).Length -ne [int64]$entry.size) {
            throw "Backup verification failed: $($entry.relative_path)"
        }
    }
    return [ordered]@{ path = $Destination; file_count = $manifest.Count
        manifest_sha256 = Get-Sha256 $manifestPath; verified = $true }
}
$proc = $null
$script:ValidatedEvidenceRoot = $null
try {
    if (-not $Host.UI -or -not $Host.UI.RawUI) { throw 'Interactive console required; unattended invocation is prohibited.' }
    $approval = Read-Host 'Type exactly APPROVE PAPER INSTALL to inventory, back up and install this verified PAPER build'
    Add-Gate 'operator_approval' ($approval -ceq 'APPROVE PAPER INSTALL') 'Explicit interactive approval required.'
    if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) { throw 'Windows is required.' }
    $os = Get-CimInstance Win32_OperatingSystem
    $cs = Get-CimInstance Win32_ComputerSystem
    Add-Gate 'windows_10' ($os.Caption -match 'Windows 10') ([string]$os.Caption)
    Add-Gate 'minimum_ram' ([int64]$cs.TotalPhysicalMemory -ge 3GB) ("RAM bytes: " + $cs.TotalPhysicalMemory)
    $evidenceFull = [IO.Path]::GetFullPath($EvidenceRoot).TrimEnd('\') + '\'
    foreach ($protectedRoot in @(
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'),
        (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData')
    )) {
        $protectedFull = [IO.Path]::GetFullPath($protectedRoot).TrimEnd('\') + '\'
        if ($evidenceFull.StartsWith($protectedFull, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw 'Evidence/backup destination must be outside the application and persistent-data roots.'
        }
    }
    Add-Gate 'pinned_baseline_provenance' ($ExpectedBaselineSha.ToLowerInvariant() -eq $PinnedBaselineSha) 'Expected baseline SHA must match the verified main baseline.'
    Add-Gate 'pinned_installer_provenance' ($ExpectedInstallerSha256.ToUpperInvariant() -eq $PinnedInstallerSha256) 'Expected installer SHA-256 must match the CI-pinned installer.'
    $script:ValidatedEvidenceRoot = $EvidenceRoot
    $pre = Get-Inventory
    $script:Evidence.pre_install_inventory = $pre
    Add-Gate 'pre_install_inventory' $true 'Read-only inventory captured; secrets are not exported.'
    Add-Gate 'no_running_vst_processes' (@($pre.processes).Count -eq 0) 'Existing VST writers must be stopped before backup.'
    Add-Gate 'minimum_free_disk' ($pre.hardware.system_drive_free_bytes -ge 2GB) 'At least 2 GiB free required.'
    if (@($pre.startup.scheduled_tasks).Count -or @($pre.startup.services).Count -or @($pre.startup.run_entries).Count -or @($pre.startup.startup_files).Count) {
        throw 'Existing VST autostart/task/service entry detected; preserve and investigate before continuing.'
    }
    New-Item -ItemType Directory -Force -Path $EvidenceRoot | Out-Null
    $stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')
    $backupPath = Join-Path $EvidenceRoot ("backup-" + $stamp)
    if (Test-Path -LiteralPath $backupPath) { throw 'Backup destination already exists; refusing overwrite.' }
    $script:Evidence.backup = Save-VerifiedBackup $pre $backupPath
    Add-Gate 'backup_sha256' $true ("Verified immutable-by-convention backup: " + $backupPath)
    $resolvedInstaller = (Resolve-Path -LiteralPath $InstallerPath -ErrorAction Stop).Path
    if ([IO.Path]::GetFileName($resolvedInstaller) -cne 'VazaoSovereignTrader-Setup-2026.11.1.exe') {
        throw 'Installer filename does not match the pinned release.'
    }
    $actualHash = Get-Sha256 $resolvedInstaller
    Add-Gate 'installer_sha256' ($actualHash -eq $PinnedInstallerSha256 -and $actualHash -eq $ExpectedInstallerSha256.ToUpperInvariant()) 'Exact local installer SHA-256 must match CI provenance.'
    $script:Evidence.installer = [ordered]@{ filename = [IO.Path]::GetFileName($resolvedInstaller)
        sha256 = $actualHash; baseline_sha = $ExpectedBaselineSha.ToLowerInvariant() }
    $continue = Read-Host 'Backup and installer gates passed. Type INSTALL PAPER to launch the interactive installer'
    Add-Gate 'install_confirmation' ($continue -ceq 'INSTALL PAPER') 'Separate confirmation required immediately before installation.'
    $installer = Start-Process -FilePath $resolvedInstaller -PassThru -Wait
    Add-Gate 'installer_exit' ($installer.ExitCode -eq 0) ("Installer exit code: " + $installer.ExitCode)
    $installRoot = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'
    $engine = Join-Path $installRoot 'VazaoSovereignTrader.exe'
    $configPath = Join-Path $installRoot 'config\config.local.json'
    Add-Gate 'installed_engine' (Test-Path -LiteralPath $engine -PathType Leaf) 'Expected per-user engine executable.'
    $script:Evidence.paper_config = Assert-PaperConfig $configPath
    Add-Gate 'paper_config' $true 'Explicit PAPER, observational-only, no real authority, loopback and no credential values.'
    $post = Get-Inventory
    Assert-ExistingDataPreserved $pre $post $configPath
    Add-Gate 'existing_user_data_preserved' $true 'Pre-existing persistent data and local config retain their pre-install SHA-256.'
    Add-Gate 'no_autostart_after_install' (@($post.startup.scheduled_tasks).Count -eq 0 -and
        @($post.startup.services).Count -eq 0 -and @($post.startup.run_entries).Count -eq 0 -and
        @($post.startup.startup_files).Count -eq 0) 'No VST autostart artifacts.'
    Add-Gate 'no_auto_launch_after_install' (@($post.processes).Count -eq 0) 'Installer did not launch VST automatically.'
    $script:Evidence.post_install_inventory = $post
    $proc = Start-Process -FilePath $engine -WorkingDirectory $installRoot -PassThru
    $healthUri = 'http://127.0.0.1:8765/health'
    $ready = $false
    for ($i = 0; $i -lt 60; $i++) {
        $proc.Refresh()
        if ($proc.HasExited) { throw "Engine exited before health check: $($proc.ExitCode)" }
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $healthUri -TimeoutSec 2
            if ($response.StatusCode -eq 200) { $ready = $true; break }
        } catch { }
        Start-Sleep -Seconds 1
    }
    Add-Gate 'paper_health' $ready 'Loopback health endpoint returned HTTP 200 while explicit PAPER config was verified.'
    $deadline = (Get-Date).AddMinutes($SessionMinutes)
    $cadencePath = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData\market-data\radar\market_data_health.json'
    $lastCpuByPid = @{}
    foreach ($item in @(Get-VstProcessObjects)) { $lastCpuByPid[[string]$item.Id] = $item.TotalProcessorTime.TotalSeconds }
    $lastAt = [DateTime]::UtcNow
    $lastCadenceUtc = $null
    $script:Evidence.cadence_intervals_seconds = @()
    $highPrivateSamples = 0
    $lowRamSamples = 0
    $highCpuSamples = 0
    while ([DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Seconds 10
        $proc.Refresh()
        if ($proc.HasExited) { throw "Engine exited during PAPER session: $($proc.ExitCode)" }
        $now = [DateTime]::UtcNow
        $elapsed = ($now - $lastAt).TotalSeconds
        $totalPrivateBytes = [int64]0
        $totalWorkingSetBytes = [int64]0
        $totalCpuDeltaSeconds = [double]0
        $nextCpuByPid = @{}
        $processObjects = @(Get-VstProcessObjects)
        foreach ($item in $processObjects) {
            $item.Refresh()
            $pidKey = [string]$item.Id
            $totalPrivateBytes += [int64]$item.PrivateMemorySize64
            $totalWorkingSetBytes += [int64]$item.WorkingSet64
            $cpuSeconds = [double]$item.TotalProcessorTime.TotalSeconds
            if ($lastCpuByPid.ContainsKey($pidKey)) { $totalCpuDeltaSeconds += [Math]::Max(0, $cpuSeconds - [double]$lastCpuByPid[$pidKey]) }
            $nextCpuByPid[$pidKey] = $cpuSeconds
        }
        $cpuPct = if ($elapsed -gt 0) { ($totalCpuDeltaSeconds / $elapsed / [Math]::Max(1, $post.hardware.logical_cores)) * 100 } else { 0 }
        $osNow = Get-CimInstance Win32_OperatingSystem
        $cadenceUtc = $null
        $cadenceInterval = $null
        if (Test-Path -LiteralPath $cadencePath) {
            $cadenceUtc = (Get-Item -LiteralPath $cadencePath).LastWriteTimeUtc
            if ($null -ne $lastCadenceUtc -and $cadenceUtc -gt $lastCadenceUtc) {
                $cadenceInterval = ($cadenceUtc - $lastCadenceUtc).TotalSeconds
                $script:Evidence.cadence_intervals_seconds += [Math]::Round($cadenceInterval, 3)
            }
            $lastCadenceUtc = $cadenceUtc
        }
        $sample = [ordered]@{ timestamp_utc = $now.ToString('o')
            vst_process_count = $processObjects.Count
            private_bytes = $totalPrivateBytes
            working_set_bytes = $totalWorkingSetBytes
            cpu_pct_machine = [Math]::Round($cpuPct, 2)
            available_ram_bytes = [int64]$osNow.FreePhysicalMemory * 1024
            cadence_file_last_write_utc = if ($cadenceUtc) { $cadenceUtc.ToString('o') } else { $null }
            cadence_interval_seconds = $cadenceInterval }
        $script:Evidence.samples += $sample
        $highPrivateSamples = if ($sample.private_bytes -gt 900MB) { $highPrivateSamples + 1 } else { 0 }
        $lowRamSamples = if ($sample.available_ram_bytes -lt 300MB) { $lowRamSamples + 1 } else { 0 }
        $highCpuSamples = if ($sample.cpu_pct_machine -gt 70) { $highCpuSamples + 1 } else { 0 }
        if ($highPrivateSamples -ge 30 -or $lowRamSamples -ge 6 -or $highCpuSamples -ge 6) {
            throw 'Sustained hard resource ceiling exceeded; initiating fail-closed stop.'
        }
        $lastCpuByPid = $nextCpuByPid; $lastAt = $now
    }
    $stopScript = Join-Path $installRoot 'scripts\stop_market_data_service.ps1'
    if (Test-Path -LiteralPath $stopScript) {
        & (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -ExecutionPolicy Bypass -File $stopScript
        if ($LASTEXITCODE -ne 0) { throw 'Graceful market-data stop helper failed.' }
    }
    if ($proc -and -not $proc.HasExited) {
        $proc.CloseMainWindow() | Out-Null
        if (-not $proc.WaitForExit(30000)) { throw 'Engine did not stop cooperatively; do not kill or uninstall it.' }
    }
    $remainingAfterStop = @(Get-VstProcesses)
    Add-Gate 'graceful_stop' ($proc.HasExited -and $remainingAfterStop.Count -eq 0) 'Engine and all named VST worker processes exited after controlled session.'
    $sortedCadence = @($script:Evidence.cadence_intervals_seconds | Sort-Object)
    if ($sortedCadence.Count -gt 0) {
        $medianIndex = [int][Math]::Floor(($sortedCadence.Count - 1) / 2)
        $p95Index = [Math]::Max(0, [int][Math]::Ceiling($sortedCadence.Count * 0.95) - 1)
        $script:Evidence.cadence_summary = [ordered]@{ samples = $sortedCadence.Count
            median_seconds = $sortedCadence[$medianIndex]
            p95_seconds = $sortedCadence[$p95Index]
            worst_seconds = $sortedCadence[$sortedCadence.Count - 1] }
    } else {
        $script:Evidence.cadence_summary = [ordered]@{ samples = 0; status = 'NO_CADENCE_UPDATES_OBSERVED' }
    }
    Add-Gate 'cadence_observed' ($sortedCadence.Count -gt 0) 'At least one advancing local market-data health timestamp was observed.'
    $proc = Start-Process -FilePath $engine -WorkingDirectory $installRoot -PassThru
    $restartReady = $false
    for ($i = 0; $i -lt 60; $i++) {
        $proc.Refresh()
        if ($proc.HasExited) { throw 'Engine exited during controlled restart.' }
        try {
            $restartResponse = Invoke-WebRequest -UseBasicParsing -Uri $healthUri -TimeoutSec 2
            if ($restartResponse.StatusCode -eq 200) { $restartReady = $true; break }
        } catch { }
        Start-Sleep -Seconds 1
    }
    Add-Gate 'manual_restart_health' $restartReady 'A second explicit PAPER start returned HTTP 200.'
    if ($proc -and -not $proc.HasExited) {
        $proc.CloseMainWindow() | Out-Null
        if (-not $proc.WaitForExit(30000)) { throw 'Restarted engine did not stop cooperatively.' }
    }
    $remainingAfterRestart = @(Get-VstProcesses)
    Add-Gate 'restart_stop' ($proc.HasExited -and $remainingAfterRestart.Count -eq 0) 'Restarted engine and all named VST worker processes exited cooperatively.'
    $script:Evidence.reboot_check = 'NOT_PERFORMED_BY_AUTOMATION_NO_AUTOSTART; operator must reboot manually and verify no VST process starts.'
    $script:Evidence.result = 'PASS_WITH_REBOOT_CHECK_PENDING'
}
catch {
    if ($proc -and -not $proc.HasExited) {
        try {
            $stopScriptOnFailure = Join-Path (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader') 'scripts\stop_market_data_service.ps1'
            if (Test-Path -LiteralPath $stopScriptOnFailure) {
                & (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -ExecutionPolicy Bypass -File $stopScriptOnFailure
            }
            $proc.CloseMainWindow() | Out-Null
            [void]$proc.WaitForExit(30000)
        } catch { }
    }
    $script:Evidence.failure = $_.Exception.Message
    $script:Evidence.result = 'FAIL'
    Write-Error ("Acceptance stopped fail-closed: " + $_.Exception.Message)
}
finally {
    $script:Evidence.finished_utc = [DateTime]::UtcNow.ToString('o')
    $reportRoot = $script:ValidatedEvidenceRoot
    if ([string]::IsNullOrWhiteSpace([string]$reportRoot)) {
        $reportRoot = Join-Path $env:USERPROFILE 'Documents\VST-PAPER-Acceptance'
    }
    if (-not (Test-Path -LiteralPath $reportRoot)) {
        New-Item -ItemType Directory -Force -Path $reportRoot | Out-Null
    }
    $report = Join-Path $reportRoot ("paper-acceptance-" + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + '.json')
    $script:Evidence | ConvertTo-Json -Depth 15 | Set-Content -LiteralPath $report -Encoding UTF8
    Write-Host ("Evidence: " + $report)
    Write-Host ("RESULT: " + $script:Evidence.result)
}
if ($script:Evidence.result -ne 'PASS' -and $script:Evidence.result -ne 'PASS_WITH_REBOOT_CHECK_PENDING') { exit 1 }
