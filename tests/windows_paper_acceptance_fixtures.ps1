param([Parameter(Mandatory=$true)][string]$OrchestratorPath)
$ErrorActionPreference = 'Stop'
$tokens = $null; $parseErrors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($OrchestratorPath, [ref]$tokens, [ref]$parseErrors)
if ($parseErrors.Count) { throw ($parseErrors | Out-String) }
$required = @('Test-OperatorApproval','Test-MinimumPhysicalRam','Test-MinimumAvailableRam','Test-HealthLivenessPayload','Test-HealthPayload','Test-EngineStoppedHealthPayload','Test-MarketDataServiceHealthPayload','Assert-NoCredentialValues','Assert-PortAvailable','Get-OptionalProperty','Assert-PaperConfig','Get-EffectiveVaultPath','Write-BackupManifest','Get-CadenceAssessment','Invoke-AuthenticatedEngineStart','Invoke-AuthenticatedEngineStop','Get-Sha256','Save-VerifiedBackup')
foreach ($name in $required) {
    $functionAst = $ast.Find({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq $name }, $true)
    if (-not $functionAst) { throw "Missing helper function: $name" }
    Invoke-Expression $functionAst.Extent.Text
}

if (-not (Test-OperatorApproval 'APPROVE PAPER INSTALL')) { throw 'Exact operator approval fixture rejected.' }
if (Test-OperatorApproval 'approve paper install') { throw 'Case-insensitive operator approval was incorrectly accepted.' }
if (-not (Test-MinimumPhysicalRam 2560MB) -or -not (Test-MinimumPhysicalRam 3GB) -or (Test-MinimumPhysicalRam (2560MB - 1))) {
    throw 'Physical RAM threshold fixture matrix failed.'
}
if (-not (Test-MinimumAvailableRam 512MB) -or -not (Test-MinimumAvailableRam 2GB) -or (Test-MinimumAvailableRam (512MB - 1))) {
    throw 'Available RAM threshold fixture matrix failed.'
}

$goodHealth = '{"ok":true,"service":"VazaoSovereignTrader","mode":"PAPER","engine_status":"RUNNING","engine_running":true}' | ConvertFrom-Json
$badMode = '{"ok":true,"service":"VazaoSovereignTrader","mode":"LIVE","engine_status":"RUNNING","engine_running":true}' | ConvertFrom-Json
$stopped = '{"ok":true,"service":"VazaoSovereignTrader","mode":"PAPER","engine_status":"OFF","engine_running":false}' | ConvertFrom-Json
if (-not (Test-HealthLivenessPayload $goodHealth)) { throw 'Valid PAPER API liveness fixture rejected.' }
if (-not (Test-HealthLivenessPayload $stopped)) { throw 'Stopped PAPER API liveness fixture rejected.' }
if (-not (Test-HealthPayload $goodHealth)) { throw 'Valid RUNNING PAPER health fixture rejected.' }
if (Test-HealthPayload $badMode) { throw 'LIVE health fixture incorrectly accepted.' }
if (Test-HealthPayload $stopped) { throw 'Stopped engine health fixture incorrectly accepted.' }
if (-not (Test-EngineStoppedHealthPayload $stopped)) { throw 'OFF engine fixture incorrectly rejected.' }
if (Test-EngineStoppedHealthPayload $goodHealth) { throw 'RUNNING engine incorrectly accepted as stopped.' }
$script:MarketDataServiceStartedAtMs = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() - 60000
$goodMarketData = ('{"service":"vst_public_market_data","status":"RUNNING","timestamp_ms":' + [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() + ',"all_workers_running":true,"all_worker_heartbeats_fresh":true,"paper_only":true,"private_account_access":false,"orders_submitted":false,"execution_authorized":false}') | ConvertFrom-Json
$badMarketData = ('{"service":"vst_public_market_data","status":"DEGRADED","timestamp_ms":' + [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() + ',"all_workers_running":false,"all_worker_heartbeats_fresh":false,"paper_only":true,"private_account_access":false,"orders_submitted":false,"execution_authorized":false}') | ConvertFrom-Json
$staleMarketData = ('{"service":"vst_public_market_data","status":"RUNNING","timestamp_ms":' + ([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() - 31000) + ',"all_workers_running":true,"all_worker_heartbeats_fresh":true,"paper_only":true,"private_account_access":false,"orders_submitted":false,"execution_authorized":false}') | ConvertFrom-Json
$preStartMarketData = ('{"service":"vst_public_market_data","status":"RUNNING","timestamp_ms":' + ($script:MarketDataServiceStartedAtMs - 1000) + ',"all_workers_running":true,"all_worker_heartbeats_fresh":true,"paper_only":true,"private_account_access":false,"orders_submitted":false,"execution_authorized":false}') | ConvertFrom-Json
$futureMarketData = ('{"service":"vst_public_market_data","status":"RUNNING","timestamp_ms":' + ([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() + 1000) + ',"all_workers_running":true,"all_worker_heartbeats_fresh":true,"paper_only":true,"private_account_access":false,"orders_submitted":false,"execution_authorized":false}') | ConvertFrom-Json
$invalidTimestampMarketData = '{"service":"vst_public_market_data","status":"RUNNING","timestamp_ms":"not-a-number","all_workers_running":true,"all_worker_heartbeats_fresh":true,"paper_only":true,"private_account_access":false,"orders_submitted":false,"execution_authorized":false}' | ConvertFrom-Json
$missingTimestampMarketData = '{"service":"vst_public_market_data","status":"RUNNING","all_workers_running":true,"all_worker_heartbeats_fresh":true,"paper_only":true,"private_account_access":false,"orders_submitted":false,"execution_authorized":false}' | ConvertFrom-Json
if (-not (Test-MarketDataServiceHealthPayload $goodMarketData)) { throw 'Healthy, fresh public market-data supervisor fixture rejected.' }
if (Test-MarketDataServiceHealthPayload $badMarketData) { throw 'Degraded public market-data supervisor fixture incorrectly accepted.' }
if (Test-MarketDataServiceHealthPayload $staleMarketData) { throw 'Stale supervisor health timestamp was incorrectly accepted.' }
if (Test-MarketDataServiceHealthPayload $preStartMarketData) { throw 'Pre-start supervisor health timestamp was incorrectly accepted.' }
if (Test-MarketDataServiceHealthPayload $futureMarketData) { throw 'Future supervisor health timestamp was incorrectly accepted.' }
if (Test-MarketDataServiceHealthPayload $invalidTimestampMarketData) { throw 'Invalid supervisor health timestamp was incorrectly accepted.' }
if (Test-MarketDataServiceHealthPayload $missingTimestampMarketData) { throw 'Missing supervisor health timestamp was incorrectly accepted.' }
if (Test-MarketDataServiceHealthPayload $goodMarketData 0) { throw 'Invalid maximum health age was incorrectly accepted.' }

$nestedCredential = '{"mode":"PAPER","exchanges":{"binance":{"settings":{"api_key":"must-not-pass"}}}}' | ConvertFrom-Json
$credentialRejected = $false
try { Assert-NoCredentialValues $nestedCredential } catch { $credentialRejected = $true }
if (-not $credentialRejected) { throw 'Nested credential fixture was not rejected.' }
$envReferences = '{"exchanges":{"binance":{"api_key_env":"BINANCE_KEY","private_env":"BINANCE_PRIVATE"}}}' | ConvertFrom-Json
Assert-NoCredentialValues $envReferences
foreach ($rawCredentialJson in @(
    '{"private":"raw-private-material"}',
    '{"key":"raw-key-material"}',
    '{"private_key":"raw-private-key-material"}',
    '{"credentials":{"signingKey":"raw-signing-key-material"}}'
)) {
    $rawCredential = $rawCredentialJson | ConvertFrom-Json
    $rawCredentialRejected = $false
    try { Assert-NoCredentialValues $rawCredential } catch { $rawCredentialRejected = $true }
    if (-not $rawCredentialRejected) { throw "Raw private/key credential fixture was not rejected: $rawCredentialJson" }
}

$temp = Join-Path ([IO.Path]::GetTempPath()) ('vst-fixture-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $temp | Out-Null
$previousLocalAppData = $env:LOCALAPPDATA
try {
    $env:LOCALAPPDATA = Join-Path $temp 'localappdata'
    New-Item -ItemType Directory -Path $env:LOCALAPPDATA | Out-Null
    $emptyInventory = [pscustomobject]@{ file_hashes = @() }
    $emptyBackup = Save-VerifiedBackup $emptyInventory (Join-Path $temp 'backup-empty')
    if (-not $emptyBackup.verified -or $emptyBackup.file_count -ne 0) { throw 'Empty-source backup did not verify as an empty backup.' }
    $manifestPath = Join-Path $emptyBackup.path 'SHA256-MANIFEST.json'
    $manifestText = Get-Content -LiteralPath $manifestPath -Raw
    if ($manifestText.Trim() -ne '[]') { throw 'Empty backup manifest must be a JSON array.' }
    $emptyParsed = @()
    if ($manifestText.Trim() -ne '[]') { $emptyParsed = @(ConvertFrom-Json -InputObject $manifestText -ErrorAction Stop) }
    if ($emptyParsed.Count -ne 0) { throw 'Empty backup manifest did not round-trip as empty.' }
} finally {
    $env:LOCALAPPDATA = $previousLocalAppData
    Remove-Item -LiteralPath $temp -Recurse -Force
}

$now = [DateTime]::UtcNow
$sessionStart = $now.AddMinutes(-2)
$fresh = Get-CadenceAssessment @(10,10,10) $sessionStart $now.AddSeconds(-5) $now 30 3
$stale = Get-CadenceAssessment @(10,10,10) $sessionStart $now.AddSeconds(-90) $now 30 3
$old = Get-CadenceAssessment @(10,10,10) $sessionStart $sessionStart.AddSeconds(-1) $now 30 3
$single = Get-CadenceAssessment @(10) $sessionStart $now.AddSeconds(-5) $now 30 3
if (-not $fresh.passed -or $stale.passed -or $old.passed -or $single.passed) { throw 'Cadence fixture matrix failed.' }


New-Item -ItemType Directory -Path $temp -Force | Out-Null
$configPath = Join-Path $temp 'paper-config.json'
$validConfig = '{"mode":"PAPER","radar":{"observational_only":true},"autonomous_execution":{"allow_real":false,"auto_promote_real":false},"server":{"host":"127.0.0.1","port":8765,"local_control_token_env":"VST_LOCAL_TOKEN"},"engine":{"shutdown_timeout_seconds":60}}'
$validConfig | Set-Content -LiteralPath $configPath -Encoding UTF8
$validatedConfig = Assert-PaperConfig $configPath
if ($validatedConfig.shutdown_budget_seconds -ne 60 -or $validatedConfig.stop_http_timeout_seconds -ne 75) {
    throw 'Configured engine shutdown budget was not converted to a bounded HTTP timeout with response slack.'
}
$defaultBudgetConfig = '{"mode":"PAPER","radar":{"observational_only":true},"autonomous_execution":{"allow_real":false,"auto_promote_real":false},"server":{"host":"127.0.0.1","port":8765}}'
$defaultBudgetConfig | Set-Content -LiteralPath $configPath -Encoding UTF8
$defaultBudget = Assert-PaperConfig $configPath
if ($defaultBudget.shutdown_budget_seconds -ne 8 -or $defaultBudget.stop_http_timeout_seconds -ne 23) {
    throw 'Missing optional fast_path/engine shutdown settings did not use safe defaults.'
}
$invalidConfig = '{"mode":"PAPER","radar":{"observational_only":"true"},"autonomous_execution":{"allow_real":"false","auto_promote_real":false},"server":{"host":"127.0.0.1","port":8765}}'
$invalidConfig | Set-Content -LiteralPath $configPath -Encoding UTF8
$typedBooleanRejected = $false
try { [void](Assert-PaperConfig $configPath) } catch { $typedBooleanRejected = $true }
if (-not $typedBooleanRejected) { throw 'String-valued PAPER authority flags were incorrectly accepted.' }
$invalidFastPath = '{"mode":"PAPER","radar":{"observational_only":true},"autonomous_execution":{"allow_real":false,"auto_promote_real":false},"fast_path":{"allow_real":"false"},"server":{"host":"127.0.0.1","port":8765}}'
$invalidFastPath | Set-Content -LiteralPath $configPath -Encoding UTF8
$fastPathRejected = $false
try { [void](Assert-PaperConfig $configPath) } catch { $fastPathRejected = $true }
if (-not $fastPathRejected) { throw 'String-valued fast_path.allow_real was incorrectly accepted.' }
$previousVaultOverride = [Environment]::GetEnvironmentVariable('VST_VAULT_PATH', 'Process')
try {
    [Environment]::SetEnvironmentVariable('VST_VAULT_PATH', (Join-Path $temp 'external-vault'), 'Process')
    $externalVaultRejected = $false
    try { [void](Get-EffectiveVaultPath) } catch { $externalVaultRejected = $true }
    if (-not $externalVaultRejected) { throw 'External VST_VAULT_PATH override was not rejected.' }
    [Environment]::SetEnvironmentVariable('VST_VAULT_PATH', (Join-Path (Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData') 'vault'), 'Process')
    $effectiveVault = Get-EffectiveVaultPath
    if (-not $effectiveVault.StartsWith((Join-Path $env:LOCALAPPDATA 'VazaoSovereignTraderData'), [System.StringComparison]::OrdinalIgnoreCase)) {
        throw 'Supported in-root Learning Vault path was not resolved.'
    }
} finally {
    [Environment]::SetEnvironmentVariable('VST_VAULT_PATH', $previousVaultOverride, 'Process')
    Remove-Item -LiteralPath $temp -Recurse -Force
}

$script:StopApiFixture = $null
function Invoke-RestMethod {
    param($Method,$Uri,$Headers,$TimeoutSec)
    $script:StopApiFixture = [ordered]@{ method=$Method; uri=$Uri; token=$Headers['X-Token']; timeout=$TimeoutSec }
    if ($Uri.EndsWith('/start')) { return @{ ok=$true; mode='PAPER' } }
    return @{ ok=$true; status='OFF'; shutdown_state='STOPPED'; active_workers=@(); safe_mode_latched=$false }
}
$startResult = Invoke-AuthenticatedEngineStart 'http://127.0.0.1:8765' ('T' * 40)
if ($startResult.mode -ne 'PAPER' -or $script:StopApiFixture.uri -ne 'http://127.0.0.1:8765/start') {
    throw 'Authenticated start fixture did not send the expected POST /start and PAPER mode.'
}
$stopResult = Invoke-AuthenticatedEngineStop 'http://127.0.0.1:8765' ('T' * 40) 75
if ($stopResult.shutdown_state -ne 'STOPPED' -or @($stopResult.active_workers).Count -ne 0) {
    throw 'Authenticated stop fixture did not require STOPPED and zero active workers.'
}
if ($script:StopApiFixture.method -ne 'Post' -or $script:StopApiFixture.uri -ne 'http://127.0.0.1:8765/stop' -or $script:StopApiFixture.token.Length -ne 40 -or $script:StopApiFixture.timeout -ne 75) {
    throw 'Authenticated stop fixture did not send the expected POST /stop header.'
}

$probe = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)
$probe.Start()
$occupiedPort = ([System.Net.IPEndPoint]$probe.LocalEndpoint).Port
$occupiedRejected = $false
try { Assert-PortAvailable $occupiedPort } catch { $occupiedRejected = $true }
finally { $probe.Stop() }
if (-not $occupiedRejected) { throw 'Occupied loopback port fixture was not rejected.' }
Write-Host 'Windows PAPER acceptance executable fixtures: PASS'
