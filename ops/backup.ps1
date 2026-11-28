# Back up the Rally database (plan.md S16 evidence; AGENTS.md §10 CON-03).
#
#     .\ops\backup.ps1                      # back up, keeping the last 10
#     .\ops\backup.ps1 -Restore <file>      # restore one into the configured database
#
# The dump is a custom-format pg_dump, so it restores into any PostgreSQL 14+ and is
# not tied to the cluster it came from. It holds data and schema; it holds no secrets,
# because secrets are injected and never stored in the database (AGENTS.md §10).
#
# NOTE: a dump of a development database contains the players' email addresses, which
# rule 6 keeps inside M1. Treat the file as private: do not commit it, do not attach it
# to a report, and keep it out of the repository (.gitignore excludes ops/backups/).

[CmdletBinding()]
param(
    [string]$Restore = "",
    [string]$BackupDir = "$env:USERPROFILE\rally-backups",
    [int]$Keep = 10
)

$ErrorActionPreference = "Stop"

# Where PostgreSQL's tools live. Override with $env:RALLY_PG_BIN if yours differ.
$pgBin = if ($env:RALLY_PG_BIN) { $env:RALLY_PG_BIN } else { "C:\Program Files\PostgreSQL\18\bin" }

# The same variables the application reads, so a backup always matches what you run.
$dbHost = if ($env:RALLY_DB_HOST) { $env:RALLY_DB_HOST } else { "127.0.0.1" }
$dbPort = if ($env:RALLY_DB_PORT) { $env:RALLY_DB_PORT } else { "5432" }
$dbName = if ($env:RALLY_DB_NAME) { $env:RALLY_DB_NAME } else { "rally" }
$dbUser = if ($env:RALLY_DB_USER) { $env:RALLY_DB_USER } else { "rally" }
if ($env:RALLY_DB_PASSWORD) { $env:PGPASSWORD = $env:RALLY_DB_PASSWORD }

if (-not (Test-Path $pgBin)) {
    throw "PostgreSQL tools not found at $pgBin. Set RALLY_PG_BIN to your bin folder."
}

if ($Restore) {
    if (-not (Test-Path $Restore)) { throw "No such backup: $Restore" }

    Write-Host "This REPLACES everything in $dbName on ${dbHost}:${dbPort}." -ForegroundColor Yellow
    $answer = Read-Host "Type the database name to confirm"
    if ($answer -ne $dbName) { Write-Host "Cancelled."; exit 1 }

    & "$pgBin\pg_restore" --clean --if-exists --no-owner `
        -h $dbHost -p $dbPort -U $dbUser -d $dbName $Restore
    Write-Host "Restored $Restore into $dbName." -ForegroundColor Green
    exit 0
}

New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$target = Join-Path $BackupDir "rally-$stamp.dump"

& "$pgBin\pg_dump" -h $dbHost -p $dbPort -U $dbUser -d $dbName -Fc -f $target

# A dump that cannot be listed is not a backup. Check before reporting success.
& "$pgBin\pg_restore" --list $target | Out-Null
if ($LASTEXITCODE -ne 0) { throw "The dump at $target could not be read back." }

$size = "{0:N0} KB" -f ((Get-Item $target).Length / 1KB)
Write-Host "Backed up $dbName to $target ($size), and read it back to check it."

# Keep the most recent $Keep, so the folder does not grow without limit.
Get-ChildItem $BackupDir -Filter "rally-*.dump" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -Skip $Keep |
    ForEach-Object { Write-Host "  removing old backup $($_.Name)"; Remove-Item $_.FullName }
