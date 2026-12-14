param([Parameter(Mandatory=$true)][string]$OrchestratorPath)
$ErrorActionPreference = 'Stop'
$tokens = $null; $parseErrors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($OrchestratorPath, [ref]$tokens, [ref]$parseErrors)
if ($parseErrors.Count) { throw ($parseErrors | Out-String) }
$required = @('Test-OperatorApproval','Test-MinimumPhysicalRam','Test-HealthPayload','Assert-NoCredentialValues','Assert-PortAvailable','Write-BackupManifest','Get-CadenceAssessment','Invoke-AuthenticatedEngineStop','Get-Sha256','Save-VerifiedBackup')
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

$goodHealth = '{"service":"VazaoSovereignTrader","mode":"PAPER","engine_running":true}' | ConvertFrom-Json
$badMode = '{"service":"VazaoSovereignTrader","mode":"LIVE","engine_running":true}' | ConvertFrom-Json
$stopped = '{"service":"VazaoSovereignTrader","mode":"PAPER","engine_running":false}' | ConvertFrom-Json
if (-not (Test-HealthPayload $goodHealth)) { throw 'Valid PAPER health fixture rejected.' }
if (Test-HealthPayload $badMode) { throw 'LIVE health fixture incorrectly accepted.' }
if (Test-HealthPayload $stopped) { throw 'Stopped engine health fixture incorrectly accepted.' }

$nestedCredential = '{"mode":"PAPER","exchanges":{"binance":{"settings":{"api_key":"must-not-pass"}}}}' | ConvertFrom-Json
$credentialRejected = $false
try { Assert-NoCredentialValues $nestedCredential } catch { $credentialRejected = $true }
if (-not $credentialRejected) { throw 'Nested credential fixture was not rejected.' }
$envReferences = '{"exchanges":{"binance":{"api_key_env":"BINANCE_KEY","private_env":"BINANCE_PRIVATE"}}}' | ConvertFrom-Json
Assert-NoCredentialValues $envReferences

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

$script:StopApiFixture = $null
function Invoke-RestMethod {
    param($Method,$Uri,$Headers,$TimeoutSec)
    $script:StopApiFixture = [ordered]@{ method=$Method; uri=$Uri; token=$Headers['X-Token']; timeout=$TimeoutSec }
    return @{ ok=$true }
}
if (-not (Invoke-AuthenticatedEngineStop 'http://127.0.0.1:8765' ('T' * 40))) { throw 'Authenticated stop helper returned false.' }
if ($script:StopApiFixture.method -ne 'Post' -or $script:StopApiFixture.uri -ne 'http://127.0.0.1:8765/stop' -or $script:StopApiFixture.token.Length -ne 40) {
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
