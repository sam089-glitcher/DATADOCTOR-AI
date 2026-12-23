[CmdletBinding()]
param(
    [ValidateSet('Validate','Build','Migrate','Start','Status','Rollback')][string]$Action='Validate',
    [string]$Project='dd-stage',
    [string]$EnvFile='.env.staging',
    [string]$PreviousEnvFile
)
$ErrorActionPreference='Stop'
if ($Project -notmatch '^dd-stage(-[a-z0-9]+)?$') { throw 'Use a separate staging project.' }
if ($Action -eq 'Rollback') {
    if (!$PreviousEnvFile) { throw 'Supply the approved image pair and unchanged staging settings.' }
    $EnvFile=$PreviousEnvFile
}
$stack=@('compose','-p',$Project,'--env-file',$EnvFile,'-f','docker-compose.yml','-f','compose.seaweed.yml','-f','docker-compose.staging.yml')
if ($Action -eq 'Rollback') { $stack+=@('-f','docker-compose.production.yml') }
function Invoke-ReleaseCompose {
    & docker @stack @args
    if ($LASTEXITCODE -ne 0) { throw 'Compose action failed. Keep ingress closed.' }
}
Invoke-ReleaseCompose config -q
if ($Action -eq 'Status') { Invoke-ReleaseCompose ps; return }
$config=(Invoke-ReleaseCompose config --format json | Out-String | ConvertFrom-Json)
$envs=$config.services.api.environment
$site=$config.services.web.environment.NEXT_PUBLIC_API_URL
if ($site -notmatch '^https://[a-zA-Z0-9.-]+(:[0-9]+)?$' -or $site -match '\.invalid' -or
    $envs.ENVIRONMENT -ne 'production' -or $envs.SECRET_KEY.Length -lt 32 -or
    $envs.CONNECTOR_KEY.Length -ne 44 -or $envs.S3_SECRET_KEY.Length -lt 24 -or
    ($envs.CORS_ORIGINS | ConvertFrom-Json) -notcontains $site) { throw 'Check HTTPS origin, CORS and mandatory secrets.' }
if ($Action -eq 'Validate') { Write-Output 'Staging configuration rendered.';return }
if ($Action -eq 'Build') { Invoke-ReleaseCompose build api web;return }
$active=@(Invoke-ReleaseCompose ps --services --status running)
if ($active | Where-Object { $_ -in 'worker','monitor','api','notifications','web' }) {
    throw 'Drain traffic and jobs, quiesce writers and verify the backup before changing releases.'
}
Invoke-ReleaseCompose up -d --wait postgres redis minio
if ($Action -eq 'Migrate') {
    Invoke-ReleaseCompose run --rm --no-deps -T api alembic upgrade head
    Invoke-ReleaseCompose run --rm --no-deps -T api alembic check
    return
}
# Refuse rollback to a build that would require a schema downgrade.
Invoke-ReleaseCompose run --rm --no-deps -T api alembic check
Invoke-ReleaseCompose up --no-build -d --wait --wait-timeout 240
Invoke-ReleaseCompose ps
