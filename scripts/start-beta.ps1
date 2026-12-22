[CmdletBinding()]
param([ValidatePattern('^[a-z][a-z0-9_-]{2,40}$')][string]$Project = 'dd-private-beta',
      [string]$EnvironmentFile = '.env.local',
      [switch]$ValidateOnly,
      [switch]$NoBuild)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
function New-DataDoctorSecret {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return [Convert]::ToBase64String($bytes).Replace('+','-').Replace('/','_').TrimEnd('=')
}
if (-not (Test-Path -LiteralPath $EnvironmentFile)) {
    $example = Get-Content -LiteralPath '.env.example' -Raw
    foreach ($name in 'SECRET_KEY','POSTGRES_PASSWORD','MINIO_ROOT_PASSWORD') {
        $example = $example -replace "(?m)^$name=.*$", "$name=$(New-DataDoctorSecret)"
    }
    $example = $example -replace '(?m)^CONNECTOR_KEY=.*$', "CONNECTOR_KEY=$(New-DataDoctorSecret)="
    $stream = [IO.File]::Open(($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($EnvironmentFile)),[IO.FileMode]::CreateNew)
    try {
        $encoded = [Text.Encoding]::UTF8.GetBytes($example)
        $stream.Write($encoded,0,$encoded.Length)
    } finally { $stream.Dispose() }
    Write-Host "Created private settings. Protect this file and back it up separately."
}
$arguments = @('compose','-p',$Project,'--env-file',$EnvironmentFile,'-f','docker-compose.yml','-f','compose.seaweed.yml')
function Invoke-DataDoctorCompose {
    & docker @arguments @args
    if ($LASTEXITCODE -ne 0) { throw 'Compose failed. Check the service logs before retrying.' }
}
Invoke-DataDoctorCompose config --quiet
if ($ValidateOnly) { Write-Host "Compose configuration accepted."; return }
if (-not $NoBuild) {
    Invoke-DataDoctorCompose build api
    Invoke-DataDoctorCompose build web
}
Invoke-DataDoctorCompose up --no-build -d --wait --wait-timeout 300
Invoke-DataDoctorCompose ps
