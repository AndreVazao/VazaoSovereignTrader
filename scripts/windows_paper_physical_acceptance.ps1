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
    $stream = [System.IO.File]::OpenRead($Path)
    $algorithm = [System.Security.Cryptography.SHA256]::Create()
    try {
        return ([BitConverter]::ToString($algorithm.ComputeHash($stream))).Replace('-', '').ToUpperInvariant()
    }
    finally {
        $algorithm.Dispose()
        $stream.Dispose()
    }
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
function Get-VstWorkerProcessObjects {
    $names = @('VazaoSovereignTrader-MarketData', 'VazaoSovereignTrader-MarketDataService',
        'VazaoSovereignTrader-Radar', 'VazaoSovereignTrader-TopOfBook',
        'VazaoSovereignTrader-L2', 'VazaoSovereignTrader-L2Research')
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
            $actionText = @($_.Actions | ForEach-Object {
                @([string]$_.Execute, [string]$_.Arguments, [string]$_.WorkingDirectory) -join ' '
            }) -join ' '
            $_.TaskName -match 'VazaoSovereignTrader|VST' -or
            $_.TaskPath -match 'VazaoSovereignTrader|VST' -or
            $actionText -match 'VazaoSovereignTrader|VST'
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
            $shortcutShell = $null
            foreach ($file in @(Get-ChildItem -LiteralPath $startupDir -File -Recurse -Force -ErrorAction Stop)) {
                $referenceText = [string]$file.Name
                if ($file.Extension -ieq '.lnk') {
                    if ($null -eq $shortcutShell) { $shortcutShell = New-Object -ComObject WScript.Shell }
                    $shortcut = $shortcutShell.CreateShortcut($file.FullName)
                    $referenceText += ' ' + [string]$shortcut.TargetPath + ' ' + [string]$shortcut.Arguments
                } elseif ($file.Extension -in @('.ps1', '.bat', '.cmd', '.vbs', '.js')) {
                    $referenceText += ' ' + (Get-Content -LiteralPath $file.FullName -Raw -ErrorAction Stop)
                }
                if ($referenceText -match 'VST|VazaoSovereignTrader') {
                    $startupFiles += [ordered]@{ path = $file.FullName; name = $file.Name }
                }
            }
        }
    }
    $runKeys = @()
    foreach ($key in @(
        'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run',
        'HKCU:\Software\Microsoft\Windows\CurrentVersion\RunOnce',
        'HKLM:\Software\Microsoft\Windows\CurrentVersion\Run',
        'HKLM:\Software\Microsoft\Windows\CurrentVersion\RunOnce',
        'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run',
        'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\RunOnce'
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
function Get-EffectiveVaultPath {
    # Only the current process environment is inherited by the child API host.
    $override = [Environment]::GetEnvironmentVariable('VST_VAULT_PATH', 'Process')
    $dataRoot = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData'
    if ([string]::IsNullOrWhiteSpace($override)) { return (Join-Path $dataRoot 'vault') }
    $resolved = [IO.Path]::GetFullPath([Environment]::ExpandEnvironmentVariables($override))
    $dataFull = [IO.Path]::GetFullPath($dataRoot).TrimEnd('\') + '\'
    if (-not $resolved.StartsWith($dataFull, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw 'VST_VAULT_PATH points outside the backed-up LOCALAPPDATA data root. External vault overrides are unsupported by this acceptance script; back up and migrate them separately before retrying.'
    }
    return $resolved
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
            $rootItem = Get-Item -LiteralPath $root -Force
            if (($rootItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw "Backup root is a reparse point and cannot be safely inventoried: $root"
            }
            $reparseEntries = @(Get-ChildItem -LiteralPath $root -Recurse -Force -ErrorAction Stop |
                Where-Object { ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 })
            if ($reparseEntries.Count -gt 0) {
                throw "Backup root contains a junction/symlink; externalized data is not supported: $($reparseEntries[0].FullName)"
            }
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
        effective_vault_path = Get-EffectiveVaultPath
    }
}
function Test-OperatorApproval([string]$Value) {
    return ($Value -ceq 'APPROVE PAPER INSTALL')
}
function Test-MinimumPhysicalRam([int64]$RamBytes) {
    return ($RamBytes -ge 2560MB)
}
function Test-MinimumAvailableRam([int64]$AvailableRamBytes) {
    # Target Windows 10 PC has ~3 GiB physical RAM; 512 MiB idle headroom is a preflight floor.
    return ($AvailableRamBytes -ge 512MB)
}
function Test-HealthLivenessPayload($Payload) {
    return ($null -ne $Payload -and $Payload.ok -eq $true -and
        [string]$Payload.service -ceq 'VazaoSovereignTrader' -and
        [string]$Payload.mode -ceq 'PAPER')
}
function Test-HealthPayload($Payload) {
    if (-not (Test-HealthLivenessPayload $Payload)) { return $false }
    return ($Payload.engine_running -eq $true)
}
function Test-EngineStoppedHealthPayload($Payload) {
    if (-not (Test-HealthLivenessPayload $Payload)) { return $false }
    $engineStatus = [string]$Payload.engine_status
    return ($Payload.engine_running -eq $false -and $engineStatus -ceq 'OFF')
}
function Test-MarketDataServiceHealthPayload($Payload, [int]$MaxAgeSeconds = 30) {
    if ($null -eq $Payload -or $MaxAgeSeconds -lt 1) { return $false }
    $timestampProperty = $Payload.PSObject.Properties['timestamp_ms']
    if ($null -eq $timestampProperty) { return $false }
    try { $timestampMs = [int64]$timestampProperty.Value } catch { return $false }
    $nowMs = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
    $ageMs = $nowMs - $timestampMs
    if ($timestampMs -lt $script:MarketDataServiceStartedAtMs -or
        $ageMs -lt 0 -or $ageMs -gt ([int64]$MaxAgeSeconds * 1000)) {
        return $false
    }
    return (
        [string]$Payload.service -ceq 'vst_public_market_data' -and
        [string]$Payload.status -ceq 'RUNNING' -and
        $Payload.all_workers_running -eq $true -and
        $Payload.all_worker_heartbeats_fresh -eq $true -and
        $Payload.paper_only -eq $true -and
        $Payload.private_account_access -eq $false -and
        $Payload.orders_submitted -eq $false -and
        $Payload.execution_authorized -eq $false
    )
}
function Start-MarketDataService([string]$InstallRoot, [string]$DataRoot) {
    $serviceExe = Join-Path $InstallRoot 'VazaoSovereignTrader-MarketDataService.exe'
    if (-not (Test-Path -LiteralPath $serviceExe -PathType Leaf)) {
        throw 'Packaged public market-data supervisor executable is missing.'
    }
    $healthPath = Join-Path $DataRoot 'market_data_service_health.json'
    $script:MarketDataServiceStartedAtMs = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
    $arguments = '--app-dir "{0}" --data-dir "{1}"' -f $InstallRoot, $DataRoot
    $serviceProc = Start-Process -FilePath $serviceExe -ArgumentList $arguments -WorkingDirectory $InstallRoot -PassThru
    $script:MarketDataServiceProcess = $serviceProc
    $script:MarketDataSupervisorLaunchedByThisRun = $true
    $ready = $false
    for ($i = 0; $i -lt 90; $i++) {
        $serviceProc.Refresh()
        if ($serviceProc.HasExited) { throw "Public market-data supervisor exited before healthy status: $($serviceProc.ExitCode)" }
        $payload = $null
        try {
            if (Test-Path -LiteralPath $healthPath -PathType Leaf) {
                $payload = Get-Content -LiteralPath $healthPath -Raw | ConvertFrom-Json -ErrorAction Stop
            }
        } catch { $payload = $null }
        if ($null -ne $payload -and [int64]$payload.timestamp_ms -lt $script:MarketDataServiceStartedAtMs) {
            $payload = $null
        }
        if ($null -ne $payload -and -not [string]::IsNullOrWhiteSpace([string]$payload.shutdown_reason)) {
            throw ("Public market-data supervisor reported shutdown reason: " + [string]$payload.shutdown_reason)
        }
        if (Test-MarketDataServiceHealthPayload $payload) { $ready = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw 'Public market-data supervisor did not reach RUNNING with all fresh workers within 90 seconds.' }
    return $serviceProc
}
function Wait-MarketDataServiceStopped($ServiceProcess, [string]$HealthPath, [int]$TimeoutSeconds = 30) {
    if ($null -eq $ServiceProcess) { throw 'Market-data supervisor process handle is missing.' }
    $healthStopped = $false
    for ($i = 0; $i -lt $TimeoutSeconds; $i++) {
        $ServiceProcess.Refresh()
        if (Test-Path -LiteralPath $HealthPath -PathType Leaf) {
            try {
                $payload = Get-Content -LiteralPath $HealthPath -Raw | ConvertFrom-Json -ErrorAction Stop
                if ([int64]$payload.timestamp_ms -ge $script:MarketDataServiceStartedAtMs -and
                    [string]$payload.service -ceq 'vst_public_market_data' -and
                    [string]$payload.status -ceq 'STOPPED' -and
                    [string]$payload.shutdown_reason -cne 'worker_shutdown_timeout') {
                    $healthStopped = $true
                }
            } catch { }
        }
        if ($healthStopped -and $ServiceProcess.HasExited) { return $true }
        Start-Sleep -Seconds 1
    }
    throw 'Public market-data supervisor did not exit after confirmed cooperative STOPPED; no force-kill is permitted.'
}
function Assert-NoCredentialValues($Node, [string]$Path = 'root') {
    if ($null -eq $Node) { return }
    if ($Node -is [System.Collections.IDictionary]) {
        foreach ($key in $Node.Keys) {
            $name = [string]$key
            $value = $Node[$key]
            $childPath = "$Path.$name"
            $isEnvReference = $name.EndsWith('_env', [System.StringComparison]::OrdinalIgnoreCase)
            if (-not $isEnvReference -and $name -match '(?i)(api.?key|private.?key|private|key|secret|passphrase|token|password|credential)' -and
                $null -ne $value -and -not ($value -is [bool]) -and
                -not [string]::IsNullOrWhiteSpace([string]$value)) {
                throw "Credential-like config value is forbidden at $childPath."
            }
            Assert-NoCredentialValues $value $childPath
        }
        return
    }
    if ($Node -is [System.Management.Automation.PSCustomObject]) {
        foreach ($property in $Node.PSObject.Properties) {
            $name = [string]$property.Name
            $value = $property.Value
            $childPath = "$Path.$name"
            $isEnvReference = $name.EndsWith('_env', [System.StringComparison]::OrdinalIgnoreCase)
            if (-not $isEnvReference -and $name -match '(?i)(api.?key|private.?key|private|key|secret|passphrase|token|password|credential)' -and
                $null -ne $value -and -not ($value -is [bool]) -and
                -not [string]::IsNullOrWhiteSpace([string]$value)) {
                throw "Credential-like config value is forbidden at $childPath."
            }
            Assert-NoCredentialValues $value $childPath
        }
        return
    }
    if (($Node -is [System.Collections.IEnumerable]) -and -not ($Node -is [string])) {
        $index = 0
        foreach ($item in $Node) {
            Assert-NoCredentialValues $item "$Path[$index]"
            $index++
        }
    }
}
function Get-OptionalProperty($Object, [string]$Name) {
    if ($null -eq $Object) { return $null }
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}
function Assert-PortAvailable([int]$Port) {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $Port)
    try { $listener.Start() }
    catch { throw "Configured loopback port $Port is occupied; refusing engine launch." }
    finally { if ($listener) { $listener.Stop() } }
}
function Write-BackupManifest([string]$Destination, [object[]]$Manifest) {
    $manifestPath = Join-Path $Destination 'SHA256-MANIFEST.json'
    if (@($Manifest).Count -eq 0) {
        '[]' | Set-Content -LiteralPath $manifestPath -Encoding UTF8
    } else {
        ConvertTo-Json -InputObject @($Manifest) -Depth 6 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
    }
    return $manifestPath
}
function Get-CadenceAssessment([object[]]$Intervals, [DateTime]$SessionStartedUtc, [DateTime]$LastWriteUtc, [DateTime]$NowUtc, [int]$MaxAgeSeconds = 30, [int]$MinimumIntervals = 3) {
    $valid = @($Intervals | Where-Object { [double]$_ -gt 0 })
    $age = ($NowUtc - $LastWriteUtc).TotalSeconds
    return [ordered]@{
        passed = ($valid.Count -ge $MinimumIntervals -and $LastWriteUtc -ge $SessionStartedUtc -and $age -ge 0 -and $age -le $MaxAgeSeconds)
        interval_count = $valid.Count
        final_age_seconds = [Math]::Round($age, 3)
        minimum_intervals = $MinimumIntervals
        maximum_final_age_seconds = $MaxAgeSeconds
    }
}
function Invoke-AuthenticatedEngineStart([string]$BaseUri, [string]$Token) {
    if ([string]::IsNullOrWhiteSpace($Token)) { throw 'Local VST API token unavailable.' }
    $response = Invoke-RestMethod -Method Post -Uri ($BaseUri.TrimEnd('/') + '/start') -Headers @{ 'X-Token' = $Token } -TimeoutSec 10
    if ($null -eq $response -or $response.ok -ne $true -or [string]$response.mode -cne 'PAPER') {
        throw 'Authenticated /start API did not confirm PAPER mode.'
    }
    return $response
}
function Invoke-AuthenticatedEngineStop([string]$BaseUri, [string]$Token, [int]$TimeoutSec = 20) {
    if ([string]::IsNullOrWhiteSpace($Token)) { throw 'Local VST API token unavailable.' }
    $boundedTimeout = [Math]::Max(10, [Math]::Min(75, $TimeoutSec))
    $response = Invoke-RestMethod -Method Post -Uri ($BaseUri.TrimEnd('/') + '/stop') -Headers @{ 'X-Token' = $Token } -TimeoutSec $boundedTimeout
    if ($null -eq $response -or $response.ok -ne $true -or
        [string]$response.status -cne 'OFF' -or [string]$response.shutdown_state -cne 'STOPPED' -or
        @($response.active_workers).Count -ne 0) {
        throw 'Authenticated /stop did not confirm engine OFF, STOPPED and zero active workers.'
    }
    return $response
}
function Assert-PaperConfig([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { throw "Missing local config: $Path" }
    $cfg = Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -ErrorAction Stop
    if ([string]$cfg.mode -ne 'PAPER') { throw 'Config mode must be explicitly PAPER.' }
    if ($null -eq $cfg.radar -or $cfg.radar.observational_only -isnot [bool] -or $cfg.radar.observational_only -ne $true) {
        throw 'radar.observational_only must be a JSON boolean true.'
    }
    if ($null -eq $cfg.autonomous_execution -or
        $cfg.autonomous_execution.allow_real -isnot [bool] -or $cfg.autonomous_execution.allow_real -ne $false -or
        $cfg.autonomous_execution.auto_promote_real -isnot [bool] -or $cfg.autonomous_execution.auto_promote_real -ne $false) {
        throw 'autonomous_execution.allow_real and auto_promote_real must be JSON boolean false values.'
    }
    $fastPathConfig = Get-OptionalProperty $cfg 'fast_path'
    if ($null -ne $fastPathConfig) {
        $fastPathAllowReal = Get-OptionalProperty $fastPathConfig 'allow_real'
        if ($fastPathAllowReal -isnot [bool] -or $fastPathAllowReal -ne $false) {
            throw 'fast_path.allow_real must be a JSON boolean false when fast_path is present.'
        }
    }
    if ($null -eq $cfg.server -or [string]$cfg.server.host -cne '127.0.0.1') {
        throw 'API server must bind exactly to 127.0.0.1; ambiguous localhost/IPv6 binding is not accepted.'
    }
    $tokenEnvName = [string](Get-OptionalProperty $cfg.server 'local_control_token_env')
    if ([string]::IsNullOrWhiteSpace($tokenEnvName)) { $tokenEnvName = 'VST_LOCAL_TOKEN' }
    if ($tokenEnvName -cne 'VST_LOCAL_TOKEN') { throw 'Only the packaged VST_LOCAL_TOKEN environment name is accepted.' }
    Assert-NoCredentialValues $cfg
    $configuredShutdown = 8.0
    $engineConfig = Get-OptionalProperty $cfg 'engine'
    $configuredShutdownValue = Get-OptionalProperty $engineConfig 'shutdown_timeout_seconds'
    if ($null -ne $configuredShutdownValue) {
        try { $configuredShutdown = [double]$configuredShutdownValue } catch { throw 'engine.shutdown_timeout_seconds must be numeric.' }
    }
    $effectiveShutdown = [Math]::Max(0.1, [Math]::Min(60.0, $configuredShutdown))
    $stopHttpTimeout = [int][Math]::Ceiling($effectiveShutdown + 15.0)
    $port = [int](Get-OptionalProperty $cfg.server 'port')
    if ($port -lt 1 -or $port -gt 65535) { throw 'Configured API server port must be between 1 and 65535.' }
    return [ordered]@{ mode = 'PAPER'; observational_only = $true; allow_real = $false
        auto_promote_real = $false; loopback_only = $true; api_port = $port
        token_env_name = $tokenEnvName; credential_values_exported = $false
        shutdown_budget_seconds = $effectiveShutdown; stop_http_timeout_seconds = $stopHttpTimeout }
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
    $manifestJson = Get-Content -LiteralPath $manifestPath -Raw
    if ($manifest.Count -eq 0) {
        if ($manifestJson.Trim() -ne '[]') { throw 'Empty backup manifest must be the JSON array [].' }
        $verify = @()
    } else {
        $verify = @(ConvertFrom-Json -InputObject $manifestJson -ErrorAction Stop)
    }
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
$marketDataServiceProc = $null
$script:MarketDataServiceProcess = $null
$script:MarketDataSupervisorLaunchedByThisRun = $false
$hostLaunchedByThisRun = $false
$marketDataSupervisorLaunchedByThisRun = $false
$script:MarketDataServiceStartedAtMs = [int64]0
$apiBaseUri = $null
$apiToken = $null
$script:ValidatedEvidenceRoot = $null
try {
    if (-not $Host.UI -or -not $Host.UI.RawUI) { throw 'Interactive console required; unattended invocation is prohibited.' }
    $approval = Read-Host 'Type exactly APPROVE PAPER INSTALL to inventory, back up and install this verified PAPER build'
    $approvalAccepted = Test-OperatorApproval $approval
    Add-Gate 'operator_approval' $approvalAccepted 'Explicit interactive approval required.'
    $script:OperatorApproved = $approvalAccepted
    if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) { throw 'Windows is required.' }
    $os = Get-CimInstance Win32_OperatingSystem
    $cs = Get-CimInstance Win32_ComputerSystem
    Add-Gate 'windows_10' ($os.Caption -match 'Windows 10') ([string]$os.Caption)
    Add-Gate 'minimum_ram' (Test-MinimumPhysicalRam ([int64]$cs.TotalPhysicalMemory)) ("RAM bytes: " + $cs.TotalPhysicalMemory + '; minimum 2.5 GiB for nominal 3 GB PCs.')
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
    $effectiveVault = [string]$pre.effective_vault_path
    Add-Gate 'effective_learning_vault_backed_up' ($effectiveVault.StartsWith([IO.Path]::GetFullPath($pre.data_root).TrimEnd('\') + '\', [System.StringComparison]::OrdinalIgnoreCase)) 'Effective Learning Vault is inside the recursively inventoried and SHA-256-backed-up persistent data root; external overrides fail closed.'
    Add-Gate 'no_running_vst_processes' (@($pre.processes).Count -eq 0) 'Existing VST writers must be stopped before backup.'
    $availableRamBytes = [int64]$pre.hardware.available_ram_bytes
    Add-Gate 'minimum_available_ram' (Test-MinimumAvailableRam $availableRamBytes) ("At least 512 MiB available RAM required before installation; measured bytes: " + $availableRamBytes)
    $evidenceDriveRoot = [IO.Path]::GetPathRoot($evidenceFull)
    $evidenceDriveId = $evidenceDriveRoot.TrimEnd('\')
    $evidenceDisk = Get-CimInstance Win32_LogicalDisk -Filter ("DeviceID='" + $evidenceDriveId + "'")
    $backupBytes = [int64]0
    foreach ($entry in @($pre.file_hashes)) { $backupBytes += [int64]$entry.size }
    $requiredFreeDiskBytes = $backupBytes + 2GB
    $evidenceFreeBytes = if ($evidenceDisk) { [int64]$evidenceDisk.FreeSpace } else { [int64]0}
    $evidenceDriveIsFixed = ($null -ne $evidenceDisk -and [int]$evidenceDisk.DriveType -eq 3)
    Add-Gate 'minimum_free_disk' ($evidenceDriveIsFixed -and $evidenceFreeBytes -ge $requiredFreeDiskBytes) ("Backup volume requires " + $requiredFreeDiskBytes + " free bytes (source bytes plus 2 GiB headroom); measured: " + $evidenceFreeBytes)
    if (@($pre.startup.scheduled_tasks).Count -or @($pre.startup.services).Count -or @($pre.startup.run_entries).Count -or @($pre.startup.startup_files).Count) {
        throw 'Existing VST autostart/task/service entry detected; preserve and investigate before continuing.'
    }
    New-Item -ItemType Directory -Force -Path $EvidenceRoot | Out-Null
    $stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff')
    $backupPath = Join-Path $EvidenceRoot ("backup-" + $stamp)
    if (Test-Path -LiteralPath $backupPath) { throw 'Backup destination already exists; refusing overwrite.' }
    $script:Evidence.backup = Save-VerifiedBackup $pre $backupPath
    $script:Evidence.backup_capacity = [ordered]@{
        source_bytes = $backupBytes
        required_free_disk_bytes = $requiredFreeDiskBytes
        observed_free_disk_bytes = $evidenceFreeBytes
        destination_drive = $evidenceDriveId
    }
    Add-Gate 'backup_sha256' $true ("Verified immutable-by-convention backup: " + $backupPath)
    $externalBackupAck = Read-Host 'For VST source checkouts, untracked files or CI artifacts outside the two LOCALAPPDATA roots: type EXTERNAL BACKUP VERIFIED after a separate SHA-256 backup, or NO EXTERNAL ROOTS if none exist'
    $externalBackupPassed = ($externalBackupAck -ceq 'EXTERNAL BACKUP VERIFIED' -or $externalBackupAck -ceq 'NO EXTERNAL ROOTS')
    Add-Gate 'external_backup_acknowledgement' $externalBackupPassed 'External source checkouts/artifacts must be separately backed up and verified, or explicitly confirmed absent.'
    $resolvedInstaller = (Resolve-Path -LiteralPath $InstallerPath -ErrorAction Stop).Path
    if ([IO.Path]::GetFileName($resolvedInstaller) -cne 'VazaoSovereignTrader-Setup-2026.11.1.exe') {
        throw 'Installer filename does not match the pinned release.'
    }
    $actualHash = Get-Sha256 $resolvedInstaller
    Add-Gate 'installer_sha256' ($actualHash -eq $PinnedInstallerSha256 -and $actualHash -eq $ExpectedInstallerSha256.ToUpperInvariant()) 'Exact local installer SHA-256 must match CI provenance.'
    $stagingRoot = Join-Path $EvidenceRoot ("verified-installer-" + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff'))
    if (Test-Path -LiteralPath $stagingRoot) { throw 'Unique verified installer staging directory already exists; refusing reuse.' }
    New-Item -ItemType Directory -Path $stagingRoot -ErrorAction Stop | Out-Null
    $stagedInstaller = Join-Path $stagingRoot ([IO.Path]::GetFileName($resolvedInstaller))
    Copy-Item -LiteralPath $resolvedInstaller -Destination $stagedInstaller -ErrorAction Stop
    $stagedHash = Get-Sha256 $stagedInstaller
    Add-Gate 'staged_installer_sha256' ($stagedHash -eq $actualHash) 'Controlled staged installer copy matches the verified source SHA-256.'
    (Get-Item -LiteralPath $stagedInstaller).IsReadOnly = $true
    $script:Evidence.installer = [ordered]@{ filename = [IO.Path]::GetFileName($stagedInstaller)
        sha256 = $stagedHash; source_sha256 = $actualHash; baseline_sha = $ExpectedBaselineSha.ToLowerInvariant() }
    $continue = Read-Host 'Backup and installer gates passed. Type INSTALL PAPER to launch the interactive installer'
    Add-Gate 'install_confirmation' ($continue -ceq 'INSTALL PAPER') 'Separate confirmation required immediately before installation.'
    $installerLock = $null
    try {
        $installerLock = [System.IO.File]::Open($stagedInstaller, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::Read)
        if ((Get-Sha256 $stagedInstaller) -ne $stagedHash) { throw 'Staged installer changed after final verification.' }
        $installer = Start-Process -FilePath $stagedInstaller -PassThru -Wait
    } finally {
        if ($installerLock) { $installerLock.Dispose() }
    }
    Add-Gate 'installer_exit' ($installer.ExitCode -eq 0) ("Installer exit code: " + $installer.ExitCode)
    $installRoot = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader'
    $engine = Join-Path $installRoot 'VazaoSovereignTrader.exe'
    $configPath = Join-Path $installRoot 'config\config.local.json'
    Add-Gate 'installed_engine' (Test-Path -LiteralPath $engine -PathType Leaf) 'Expected per-user engine executable.'
    $script:Evidence.paper_config = Assert-PaperConfig $configPath
    $apiPort = [int]$script:Evidence.paper_config.api_port
    $apiBaseUri = "http://127.0.0.1:$apiPort"
    $tokenEnvName = [string]$script:Evidence.paper_config.token_env_name
    $tokenHelper = Join-Path $installRoot 'scripts\ensure_windows_token.ps1'
    Add-Gate 'local_token_helper' (Test-Path -LiteralPath $tokenHelper -PathType Leaf) 'Packaged local-token helper is required; exchange credentials are not used.'
    $tokenApproval = Read-Host 'Type CONFIGURE LOCAL TOKEN to generate/preserve only the local VST control token'
    Add-Gate 'local_token_approval' ($tokenApproval -ceq 'CONFIGURE LOCAL TOKEN') 'Separate approval required before creating/preserving the local control token.'
    & (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -ExecutionPolicy Bypass -File $tokenHelper
    if ($LASTEXITCODE -ne 0) { throw 'Local VST token helper failed.' }
    $apiToken = [Environment]::GetEnvironmentVariable($tokenEnvName, 'User')
    if ([string]::IsNullOrWhiteSpace($apiToken) -or $apiToken.Length -lt 32) { throw 'Configured local API token is missing or shorter than 32 characters.' }
    $previousProcessToken = [Environment]::GetEnvironmentVariable($tokenEnvName, 'Process')
    Add-Gate 'local_token_ready' $true 'A strong per-user VST_LOCAL_TOKEN is available; it is injected only into the API-host child environment and never recorded.'
    Add-Gate 'paper_config' $true 'Explicit PAPER, observational-only, no real authority, loopback and no credential values.'
    $post = Get-Inventory
    Assert-ExistingDataPreserved $pre $post $configPath
    Add-Gate 'existing_user_data_preserved' $true 'Pre-existing persistent data and local config retain their pre-install SHA-256.'
    Add-Gate 'no_autostart_after_install' (@($post.startup.scheduled_tasks).Count -eq 0 -and
        @($post.startup.services).Count -eq 0 -and @($post.startup.run_entries).Count -eq 0 -and
        @($post.startup.startup_files).Count -eq 0) 'No VST autostart artifacts.'
    Add-Gate 'no_auto_launch_after_install' (@($post.processes).Count -eq 0) 'Installer did not launch VST automatically.'
    $script:Evidence.post_install_inventory = $post
    Add-Gate 'post_install_available_ram' (Test-MinimumAvailableRam ([int64]$post.hardware.available_ram_bytes)) ("At least 512 MiB available RAM must remain after installation before engine start; measured bytes: " + $post.hardware.available_ram_bytes)
    Add-Gate 'post_install_free_disk' ([int64]$post.hardware.system_drive_free_bytes -ge 2GB) ("At least 2 GiB must remain on the system drive before engine start; measured bytes: " + $post.hardware.system_drive_free_bytes)
    $stopScript = Join-Path $installRoot 'scripts\stop_market_data_service.ps1'
    Add-Gate 'stop_helper_available' (Test-Path -LiteralPath $stopScript -PathType Leaf) 'Packaged cooperative market-data stop helper is required for both stop cycles.'
    Assert-PortAvailable $apiPort
    try {
        [Environment]::SetEnvironmentVariable($tokenEnvName, $apiToken, 'Process')
        $proc = Start-Process -FilePath $engine -WorkingDirectory $installRoot -PassThru
        $hostLaunchedByThisRun = $true
    } finally {
        [Environment]::SetEnvironmentVariable($tokenEnvName, $previousProcessToken, 'Process')
    }
    $healthUri = "$apiBaseUri/health"
    $apiReady = $false
    $initialHealthPayload = $null
    for ($i = 0; $i -lt 60; $i++) {
        $proc.Refresh()
        if ($proc.HasExited) { throw "API host exited before health check: $($proc.ExitCode)" }
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $healthUri -TimeoutSec 2
            if ($response.StatusCode -eq 200) {
                $candidate = $response.Content | ConvertFrom-Json -ErrorAction Stop
                if (Test-HealthLivenessPayload $candidate) {
                    $initialHealthPayload = $candidate
                    $apiReady = $true
                    break
                }
            }
        } catch { }
        Start-Sleep -Seconds 1
    }
    Add-Gate 'api_liveness' $apiReady 'Loopback API is live and reports PAPER mode before engine start.'
    if ($initialHealthPayload.engine_running -ne $true) {
        $startResult = Invoke-AuthenticatedEngineStart $apiBaseUri $apiToken
        Add-Gate 'authenticated_start_api' ($startResult.ok -eq $true -and [string]$startResult.mode -ceq 'PAPER') 'Authenticated POST /start explicitly starts only the verified PAPER engine.'
    } else {
        Add-Gate 'authenticated_start_api' $true 'Engine was already RUNNING after the manually launched API host.'
    }
    $ready = $false
    for ($i = 0; $i -lt 60; $i++) {
        $proc.Refresh()
        if ($proc.HasExited) { throw "API host exited while waiting for PAPER engine readiness: $($proc.ExitCode)" }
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
    $marketDataRoot = Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData\market-data'
    $marketDataHealthPath = Join-Path $marketDataRoot 'market_data_service_health.json'
    $cadencePath = Join-Path $marketDataRoot 'radar\market_data_health.json'
    $marketDataServiceProc = Start-MarketDataService $installRoot $marketDataRoot
    $marketDataSupervisorLaunchedByThisRun = $true
    Add-Gate 'public_market_data_supervisor_running' ($null -ne $marketDataServiceProc -and -not $marketDataServiceProc.HasExited) 'Manual supervisor start confirms all public workers healthy and PAPER-only.'
    $script:Evidence.market_data_supervisor = [ordered]@{
        initial_pid = [int]$marketDataServiceProc.Id
        initial_status = 'RUNNING'
        health_path = $marketDataHealthPath
    }
    $sessionStopwatch = [Diagnostics.Stopwatch]::StartNew()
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
    while ($sessionStopwatch.Elapsed.TotalMinutes -lt $SessionMinutes) {
        Start-Sleep -Seconds 10
        $proc.Refresh()
        if ($proc.HasExited) { throw "API host exited during PAPER session: $($proc.ExitCode)" }
        $marketDataServiceProc.Refresh()
        if ($marketDataServiceProc.HasExited) { throw 'Public market-data supervisor exited during the PAPER session.' }
        $serviceHealthPayload = $null
        try { $serviceHealthPayload = Get-Content -LiteralPath $marketDataHealthPath -Raw | ConvertFrom-Json -ErrorAction Stop } catch { }
        if (-not (Test-MarketDataServiceHealthPayload $serviceHealthPayload)) {
            throw 'Public market-data supervisor or one of its workers became unhealthy during the PAPER session.'
        }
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
            if ($null -ne $lastCadenceUtc -and $lastCadenceUtc -ge $sessionStartedUtc -and $cadenceUtc -gt $lastCadenceUtc -and $cadenceUtc -ge $sessionStartedUtc) {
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
    $cadenceAssessment = Get-CadenceAssessment @($script:Evidence.cadence_intervals_seconds) $sessionStartedUtc $lastCadenceObservedUtc ([DateTime]::UtcNow) 30 3
    $script:Evidence.cadence_assessment = $cadenceAssessment
    Add-Gate 'cadence_observed' ([bool]$cadenceAssessment.passed) 'Requires three advancing intervals, an update during this session, and final mtime age <=30 seconds.'
    $script:Evidence.stop_api_requested = $false
    $stopResult = $null
    try {
        $stopResult = Invoke-AuthenticatedEngineStop $apiBaseUri $apiToken ([int]$script:Evidence.paper_config.stop_http_timeout_seconds)
        $script:Evidence.stop_api_requested = $true
        $script:Evidence.stop_api_result = [ordered]@{
            status = [string]$stopResult.status
            shutdown_state = [string]$stopResult.shutdown_state
            active_workers = @($stopResult.active_workers)
            safe_mode_latched = [bool]$stopResult.safe_mode_latched
        }
    } catch { $script:Evidence.stop_api_error = $_.Exception.GetType().Name }
    if (Test-Path -LiteralPath $stopScript) {
        & (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -ExecutionPolicy Bypass -File $stopScript
        if ($LASTEXITCODE -ne 0) { throw 'Graceful market-data stop helper failed.' }
    }
    $marketDataStopped = Wait-MarketDataServiceStopped $marketDataServiceProc $marketDataHealthPath 30
    Add-Gate 'public_market_data_supervisor_stopped' $marketDataStopped 'Supervisor health is STOPPED and its process exited cooperatively.'
    Add-Gate 'authenticated_stop_api' ([bool]$script:Evidence.stop_api_requested) 'Authenticated POST /stop confirms engine OFF, STOPPED and no active workers.'
    $proc.Refresh()
    Add-Gate 'api_host_retained_after_stop' (-not $proc.HasExited) 'The local API host remains alive for controlled restart and local status; engine workers are stopped.'
    $stopHealthPayload = $null
    try {
        $stopHealthResponse = Invoke-WebRequest -UseBasicParsing -Uri $healthUri -TimeoutSec 3
        if ($stopHealthResponse.StatusCode -eq 200) { $stopHealthPayload = $stopHealthResponse.Content | ConvertFrom-Json -ErrorAction Stop }
    } catch { }
    Add-Gate 'engine_off_after_stop' (Test-EngineStoppedHealthPayload $stopHealthPayload) 'Loopback health confirms engine_status=OFF while the control API remains available.'
    $remainingWorkersAfterStop = @(Get-VstWorkerProcessObjects)
    Add-Gate 'graceful_stop' ($stopResult.shutdown_state -ceq 'STOPPED' -and
        @($stopResult.active_workers).Count -eq 0 -and $remainingWorkersAfterStop.Count -eq 0) 'Engine and all named VST workers reached cooperative STOPPED; API host remains available.'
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
    $restartStartResult = Invoke-AuthenticatedEngineStart $apiBaseUri $apiToken
    Add-Gate 'authenticated_restart_api' ($restartStartResult.ok -eq $true -and [string]$restartStartResult.mode -ceq 'PAPER') 'Restart uses authenticated POST /start on the existing local API host; no second process or port bind.'
    $marketDataServiceProc = Start-MarketDataService $installRoot $marketDataRoot
    Add-Gate 'restart_public_market_data_supervisor_running' ($null -ne $marketDataServiceProc -and -not $marketDataServiceProc.HasExited) 'The same packaged public supervisor is manually restarted with all workers healthy.'
    $script:Evidence.market_data_supervisor.restart_pid = [int]$marketDataServiceProc.Id
    $restartReady = $false
    for ($i = 0; $i -lt 60; $i++) {
        $proc.Refresh()
        if ($proc.HasExited) { throw 'Local API host exited during controlled engine restart.' }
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
    $restartStopResult = $null
    try {
        $restartStopResult = Invoke-AuthenticatedEngineStop $apiBaseUri $apiToken ([int]$script:Evidence.paper_config.stop_http_timeout_seconds)
        $script:Evidence.restart_stop_api_requested = $true
        $script:Evidence.restart_stop_api_result = [ordered]@{
            status = [string]$restartStopResult.status
            shutdown_state = [string]$restartStopResult.shutdown_state
            active_workers = @($restartStopResult.active_workers)
            safe_mode_latched = [bool]$restartStopResult.safe_mode_latched
        }
    } catch { $script:Evidence.restart_stop_api_error = $_.Exception.GetType().Name }
    if (Test-Path -LiteralPath $stopScript) {
        & (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -ExecutionPolicy Bypass -File $stopScript
        if ($LASTEXITCODE -ne 0) { throw 'Restart market-data stop helper failed.' }
    }
    $restartMarketDataStopped = Wait-MarketDataServiceStopped $marketDataServiceProc $marketDataHealthPath 30
    Add-Gate 'restart_public_market_data_supervisor_stopped' $restartMarketDataStopped 'Second supervisor shutdown is confirmed by health and process exit.'
    $script:Evidence.market_data_supervisor.final_status = 'STOPPED'
    Add-Gate 'restart_authenticated_stop_api' ([bool]$script:Evidence.restart_stop_api_requested) 'Authenticated POST /stop confirms engine OFF, STOPPED and no active workers after restart.'
    $proc.Refresh()
    Add-Gate 'api_host_retained_after_restart_stop' (-not $proc.HasExited) 'The same local API host remains available after the second engine stop.'
    $restartStopHealthPayload = $null
    try {
        $restartStopHealthResponse = Invoke-WebRequest -UseBasicParsing -Uri $healthUri -TimeoutSec 3
        if ($restartStopHealthResponse.StatusCode -eq 200) { $restartStopHealthPayload = $restartStopHealthResponse.Content | ConvertFrom-Json -ErrorAction Stop }
    } catch { }
    Add-Gate 'restart_engine_off' (Test-EngineStoppedHealthPayload $restartStopHealthPayload) 'Loopback health confirms engine OFF after the second stop.'
    $remainingWorkersAfterRestart = @(Get-VstWorkerProcessObjects)
    Add-Gate 'restart_stop' ($restartStopResult.shutdown_state -ceq 'STOPPED' -and
        @($restartStopResult.active_workers).Count -eq 0 -and $remainingWorkersAfterRestart.Count -eq 0) 'Restarted engine and all workers reached cooperative STOPPED; API host remains available.'
    $script:Evidence.api_host_process = [ordered]@{
        pid = [int]$proc.Id
        state = 'RUNNING_FOR_LOCAL_CONTROL'
        engine_state = 'OFF'
        active_worker_count = $remainingWorkersAfterRestart.Count
        termination = 'NOT_REQUESTED_NO_FORCE_KILL'
    }
    $script:Evidence.reboot_check = 'NOT_PERFORMED_BY_AUTOMATION_NO_AUTOSTART; operator must reboot manually and verify no VST process starts.'
    $script:Evidence.result = 'PASS_WITH_REBOOT_CHECK_PENDING'
}
catch {
    $originalFailureMessage = $_.Exception.Message
    try {
        if ($hostLaunchedByThisRun -or $marketDataSupervisorLaunchedByThisRun -or $script:MarketDataSupervisorLaunchedByThisRun) {
            if ($hostLaunchedByThisRun) { $script:Evidence.failure_cleanup_api_stop = [ordered]@{ confirmed = $false; error_type = 'not_attempted' } }
            if ($hostLaunchedByThisRun -and $apiBaseUri -and $apiToken -and $proc -and -not $proc.HasExited) {
                try {
                    $cleanupStop = Invoke-AuthenticatedEngineStop $apiBaseUri $apiToken ([int]$script:Evidence.paper_config.stop_http_timeout_seconds)
                    $script:Evidence.failure_cleanup_api_stop = [ordered]@{ status = [string]$cleanupStop.status; shutdown_state = [string]$cleanupStop.shutdown_state; active_worker_count = @($cleanupStop.active_workers).Count; confirmed = $true }
                } catch {
                    $script:Evidence.failure_cleanup_api_stop = [ordered]@{ confirmed = $false; error_type = $_.Exception.GetType().Name }
                }
            }
            if ($marketDataSupervisorLaunchedByThisRun -or $script:MarketDataSupervisorLaunchedByThisRun) {
                $stopScriptOnFailure = Join-Path (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTrader') 'scripts\stop_market_data_service.ps1'
                $helperConfirmed = $false
                if (Test-Path -LiteralPath $stopScriptOnFailure) {
                    & (Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoProfile -ExecutionPolicy Bypass -File $stopScriptOnFailure
                    $helperExitCode = $LASTEXITCODE
                    try { $helperConfirmed = ($helperExitCode -eq 0) -and [bool](Wait-MarketDataServiceStopped $script:MarketDataServiceProcess (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData\market-data\market_data_service_health.json') 30) } catch { $helperConfirmed = $false }
                    $script:Evidence.failure_cleanup_supervisor = [ordered]@{ helper_exit_code = $helperExitCode; stopped_confirmed = $helperConfirmed }
                } else { $script:Evidence.failure_cleanup_supervisor = [ordered]@{ helper_exit_code = $null; stopped_confirmed = $false } }
            }
            if (($hostLaunchedByThisRun -and -not $script:Evidence.failure_cleanup_api_stop.confirmed) -or (($marketDataSupervisorLaunchedByThisRun -or $script:MarketDataSupervisorLaunchedByThisRun) -and -not $script:Evidence.failure_cleanup_supervisor.stopped_confirmed)) {
                $script:Evidence.failure_cleanup_operator_warning = 'Shutdown is unconfirmed. Verify engine and supervisor are OFF before any rollback; do not delete, replace or restore the live Learning Vault.'
            }
            if ($proc) {
                $proc.Refresh()
                $script:Evidence.api_host_process = [ordered]@{ pid = [int]$proc.Id; state = if ($proc.HasExited) { 'EXITED_UNEXPECTEDLY' } else { 'RETAINED_FOR_LOCAL_CONTROL' }; termination = 'NOT_REQUESTED_NO_FORCE_KILL' }
            }
        }
    } catch {
        $script:Evidence.failure_cleanup_error_type = $_.Exception.GetType().Name
    }
    $script:Evidence.failure = $originalFailureMessage
    $script:Evidence.result = 'FAIL'
    Write-Error ("Acceptance stopped fail-closed: " + $originalFailureMessage)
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
        $report = Join-Path $reportRoot ("paper-acceptance-" + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff') + '.json')
        $script:Evidence | ConvertTo-Json -Depth 15 | Set-Content -LiteralPath $report -Encoding UTF8
        Write-Host ("Evidence: " + $report)
        Write-Host ("RESULT: " + $script:Evidence.result)
    }
}
if ($script:Evidence.result -ne 'PASS' -and $script:Evidence.result -ne 'PASS_WITH_REBOOT_CHECK_PENDING') { exit 1 }
