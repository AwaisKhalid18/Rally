# Run Rally the way a deployment runs it (ADR-009).
#
#     .\ops\serve.ps1                       # http://127.0.0.1:8000
#     .\ops\serve.ps1 -Listen 0.0.0.0:8000 -AllowedHosts "rally.example.com"
#
# This is NOT `manage.py runserver`. The difference matters: runserver is a development
# server that also serves /static/, and only while DEBUG is on. With DEBUG off it stops
# serving them and the site renders unstyled. Here waitress serves the app and
# WhiteNoise serves the collected static files, which is the arrangement ADR-009 chose.
#
# What it will not let you do:
#   * run without RALLY_SECRET_KEY — the development key is published in this repo,
#     and anybody holding it can forge a session cookie
#   * run without RALLY_ALLOWED_HOSTS — naming the host is how Django rejects
#     Host-header spoofing
# Both fail at boot, by design, rather than starting and being quietly unsafe.

[CmdletBinding()]
param(
    [string]$Listen = "127.0.0.1:8000",
    [string]$AllowedHosts = "127.0.0.1,localhost",
    # TLS normally terminates in front of this. Off by default so a local run over
    # plain HTTP does not redirect itself into a loop.
    [switch]$SslRedirect,
    [int]$Threads = 8
)

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
$waitress = Join-Path $root ".venv\Scripts\waitress-serve.exe"
foreach ($exe in @($python, $waitress)) {
    if (-not (Test-Path $exe)) { throw "$exe not found. Run: pip install -r requirements.txt" }
}

# The project uses a src/ layout. manage.py adds it to the path; waitress does not,
# so it is set here or `rally.wsgi` cannot be imported at all.
$env:PYTHONPATH = "src"
$env:RALLY_DEBUG = "0"
$env:RALLY_ALLOWED_HOSTS = $AllowedHosts
$env:RALLY_SSL_REDIRECT = if ($SslRedirect) { "1" } else { "0" }
# Secure cookies are the default once DEBUG is off, which is right everywhere except
# here: a local run over plain HTTP would set a Secure cookie the browser then refuses
# to send back, and sign-in would appear to succeed and then do nothing.
$env:RALLY_SECURE_COOKIES = if ($SslRedirect) { "1" } else { "0" }

if (-not $env:RALLY_SECRET_KEY) {
    Write-Host "RALLY_SECRET_KEY is not set." -ForegroundColor Yellow
    Write-Host "Generate one and keep it (the same key must be used on every restart," -ForegroundColor Yellow
    Write-Host "or every session is logged out):" -ForegroundColor Yellow
    Write-Host '  $env:RALLY_SECRET_KEY = python -c "import secrets;print(secrets.token_urlsafe(64))"'
    throw "RALLY_SECRET_KEY is required when DEBUG is off."
}

Write-Host "Collecting static files..." -ForegroundColor Cyan
& $python manage.py collectstatic --noinput | Select-Object -Last 1

Write-Host "Applying migrations..." -ForegroundColor Cyan
& $python manage.py migrate --noinput | Select-Object -Last 1

Write-Host ""
Write-Host "Rally is on http://$Listen   (Ctrl+C to stop)" -ForegroundColor Green
Write-Host "Remember the worker in a second terminal, or no email is ever sent:" -ForegroundColor DarkGray
Write-Host "  .venv\Scripts\python manage.py run_worker" -ForegroundColor DarkGray
Write-Host ""

& $waitress --listen=$Listen --threads=$Threads rally.wsgi:application
