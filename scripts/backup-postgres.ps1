[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Directory,
    [Parameter(Mandatory)][string]$Database,
    [string]$Bin = ''
)
$ErrorActionPreference = 'Stop'
if ($Database -notmatch '^[a-zA-Z0-9_-]+$') { throw 'Provide a database name, with connection settings in PG environment variables.' }
$target = (Resolve-Path -LiteralPath $Directory).Path
$archive = Join-Path $target ('datadoctor-' + [guid]::NewGuid().ToString('N') + '.dump')
$dump = if ($Bin) { Join-Path $Bin 'pg_dump' } else { 'pg_dump' }
$restore = if ($Bin) { Join-Path $Bin 'pg_restore' } else { 'pg_restore' }
& $dump --format=custom --no-password --file=$archive --dbname=$Database
if ($LASTEXITCODE -ne 0) { throw 'Backup failed. Do not use the partial dump.' }
& $restore --list $archive | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Unreadable dump catalog.' }
Write-Output $archive
