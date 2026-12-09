# VST installed Windows diagnostic
# Read-only: does not start/stop services, change configuration, or reveal secrets.
[CmdletBinding()]
param(
    [string]$OutputDirectory = (Join-Path $env:LOCALAPPDATA "VazaoSovereignTraderData\diagnostics")
)

$ErrorActionPreference = "Stop"
$installRoot = Join-Path $env:LOCALAPPDATA "VazaoSovereignTrader"
$configPath = Join-Path $installRoot "config\config.local.json"
$installedRadarDir = Join-Path $installRoot "data\radar"
$persistentDataRoot = Join-Path $env:LOCALAPPDATA "VazaoSovereignTraderData\market-data"
$persistentRadarDir = Join-Path $persistentDataRoot "radar"
$healthPath = Join-Path $persistentRadarDir "market_data_health.json"
$bootstrapPath = Join-Path $persistentRadarDir "market_data_bootstrap.json"
$radarHealthPath = Join-Path $persistentRadarDir "market_radar_health.json"
$serviceHealthPath = Join-Path $persistentDataRoot "market_data_service_health.json"
$topOfBookHealthPath = Join-Path $persistentRadarDir "top_of_book_health.json"
$l2HealthPath = Join-Path $persistentRadarDir "l2_collector_health.json"

function Get-JsonFile($Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        return [ordered]@{ exists = $false }
    }
    try {
        $raw = Get-Content -LiteralPath $Path -Raw -ErrorAction Stop
        $value = $raw | ConvertFrom-Json -ErrorAction Stop
        return [ordered]@{
            exists = $true
            valid_json = $true
            status = if ($value.PSObject.Properties.Name -contains "status") { [string]$value.status } else { $null }
            timestamp_ms = if ($value.PSObject.Properties.Name -contains "timestamp_ms") { $value.timestamp_ms } else { $null }
            service = if ($value.PSObject.Properties.Name -contains "service") { [string]$value.service } else { $null }
        }
    } catch {
        return [ordered]@{ exists = $true; valid_json = $false; error_type = $_.Exception.GetType().Name }
    }
}

function Get-FileEvidence($Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
    $item = Get-Item -LiteralPath $Path
    $version = $item.VersionInfo
    $hash = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
    return [ordered]@{
        name = $item.Name
        length_bytes = $item.Length
        last_write_utc = $item.LastWriteTimeUtc.ToString("o")
        file_version = $version.FileVersion
        product_version = $version.ProductVersion
        sha256 = $hash
    }
}

New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$timestamp = [DateTime]::UtcNow.ToString("yyyyMMdd-HHmmss")
$reportPath = Join-Path $OutputDirectory ("vst-installed-diagnostic-" + $timestamp + ".json")

$os = Get-CimInstance Win32_OperatingSystem
$computer = Get-CimInstance Win32_ComputerSystem
$processor = Get-CimInstance Win32_Processor | Select-Object -First 1
$disk = Get-CimInstance Win32_LogicalDisk -Filter ("DeviceID='" + $env:SystemDrive + "'")
$processes = @()
foreach ($processName in @("VazaoSovereignTrader", "VazaoSovereignTrader-MarketData", "VazaoSovereignTrader-MarketDataService")) {
    foreach ($process in @(Get-Process -Name $processName -ErrorAction SilentlyContinue)) {
        $processStartUtc = $null
        try { $processStartUtc = $process.StartTime.ToUniversalTime().ToString("o") } catch { }
        $processes += [ordered]@{
            name = $process.ProcessName
            pid = $process.Id
            working_set_bytes = $process.WorkingSet64
            private_memory_bytes = $process.PrivateMemorySize64
            start_time_utc = $processStartUtc
        }
    }
}

$configEvidence = [ordered]@{ exists = (Test-Path -LiteralPath $configPath); valid_json = $false }
if ($configEvidence.exists) {
    try {
        $config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json -ErrorAction Stop
        $mode = [string]$config.mode
        $radar = $config.radar
        $autonomous = $config.autonomous_execution
        $configEvidence.valid_json = $true
        $configEvidence.mode = if ($mode) { $mode.ToUpperInvariant() } else { "PAPER_DEFAULT" }
        $configEvidence.radar_enabled = [bool]$radar.enabled
        $configEvidence.observational_only = if ($null -eq $radar.observational_only) { $true } else { [bool]$radar.observational_only }
        $configEvidence.allow_real = if ($null -eq $autonomous.allow_real) { $false } else { [bool]$autonomous.allow_real }
        $configEvidence.auto_promote_real = if ($null -eq $autonomous.auto_promote_real) { $false } else { [bool]$autonomous.auto_promote_real }
        $configEvidence.public_market_data_keys_required = $false
    } catch {
        $configEvidence.error_type = $_.Exception.GetType().Name
    }
}

$httpHealth = [ordered]@{ reachable = $false; status_code = $null }
try {
    $response = Invoke-WebRequest -Uri "http://127.0.0.1:8765/health" -Method Get -TimeoutSec 3 -UseBasicParsing
    $httpHealth.reachable = $true
    $httpHealth.status_code = [int]$response.StatusCode
    try {
        $body = $response.Content | ConvertFrom-Json -ErrorAction Stop
        $httpHealth.status = if ($body.PSObject.Properties.Name -contains "status") { [string]$body.status } else { $null }
    } catch {
        $httpHealth.response_is_json = $false
    }
} catch {
    $httpHealth.error_type = $_.Exception.GetType().Name
}

$files = @()
foreach ($name in @(
    "VazaoSovereignTrader.exe",
    "VazaoSovereignTrader-MarketData.exe",
    "VazaoSovereignTrader-MarketDataService.exe",
    "VazaoSovereignTrader-Radar.exe",
    "VazaoSovereignTrader-L2.exe",
    "VazaoSovereignTrader-L2Research.exe"
)) {
    $evidence = Get-FileEvidence (Join-Path $installRoot $name)
    if ($null -ne $evidence) { $files += $evidence }
}

$report = [ordered]@{
    schema_version = 1
    generated_utc = [DateTime]::UtcNow.ToString("o")
    diagnostic_type = "read_only_installed_windows"
    privacy = @{
        hostname_included = $false
        username_included = $false
        api_tokens_included = $false
        api_token_presence_checked = $true
        server_bind_address_included = $false
        exchange_credentials_included = $false
        configuration_secrets_included = $false
    }
    installation = @{
        install_root_exists = Test-Path -LiteralPath $installRoot -PathType Container
        config = $configEvidence
        binaries = $files
    }
    system = @{
        windows_caption = [string]$os.Caption
        windows_version = [string]$os.Version
        windows_build = [string]$os.BuildNumber
        architecture = [string]$os.OSArchitecture
        total_memory_bytes = [int64]$computer.TotalPhysicalMemory
        free_memory_bytes = [int64]$os.FreePhysicalMemory * 1024
        processor_name = [string]$processor.Name
        processor_logical_cores = [int]$computer.NumberOfLogicalProcessors
        system_drive_free_bytes = if ($disk) { [int64]$disk.FreeSpace } else { $null }
    }
    runtime = @{
        processes = $processes
        user_api_token_presence_detected = -not [string]::IsNullOrEmpty([Environment]::GetEnvironmentVariable("VST_LOCAL_TOKEN", "User"))
        persistent_data_root_exists = Test-Path -LiteralPath $persistentDataRoot -PathType Container
        installed_local_radar_directory_exists = Test-Path -LiteralPath $installedRadarDir -PathType Container
        supervisor_health = (Get-JsonFile $serviceHealthPath)
        public_collector_health = (Get-JsonFile $healthPath)
        public_bootstrap_report = (Get-JsonFile $bootstrapPath)
        radar_health = (Get-JsonFile $radarHealthPath)
        top_of_book_health = (Get-JsonFile $topOfBookHealthPath)
        l2_health = (Get-JsonFile $l2HealthPath)
        local_http_health = $httpHealth
    }
    safety = @{
        diagnostic_performed_no_mutations = $true
        no_services_started_or_stopped = $true
        authentication_token_presence_only_checked = $true
        no_authentication_token_value_exported = $true
        no_exchange_credentials_read_or_exported = $true
    }
}

$report | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $reportPath -Encoding UTF8
Write-Host "VST diagnostic completed. No services or configuration were changed." -ForegroundColor Green
Write-Host ("Report: " + $reportPath)
