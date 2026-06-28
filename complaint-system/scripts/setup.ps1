# =============================================================================
#  setup.ps1 - one-time setup: virtualenv, dependencies, .env files.
#  (Thin Windows wrapper around the cross-platform scripts\dev.py engine.)
# =============================================================================
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

& "$PSScriptRoot\check-prereqs.ps1"

$python = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $python) {
    Write-Host "Python 3.11+ is required and was not found on PATH." -ForegroundColor Red
    Write-Host "Install it from https://www.python.org/downloads/ and re-run this script." -ForegroundColor Red
    exit 1
}

Write-Host "Running setup (this creates .venv and installs all dependencies) ..." -ForegroundColor Cyan
python "$root\scripts\dev.py" setup
if ($LASTEXITCODE -ne 0) { Write-Host "Setup failed." -ForegroundColor Red; exit $LASTEXITCODE }

Write-Host ""
Write-Host "------------------------------------------------------------------" -ForegroundColor Cyan
Write-Host "Optional next steps:" -ForegroundColor Cyan
Write-Host "  - Create the PostgreSQL database (needs the 'postgres' password):" -ForegroundColor Gray
Write-Host "        python `"$root\scripts\dev.py`" initdb" -ForegroundColor Gray
Write-Host "  - Install Redis (Memurai) if not already: https://www.memurai.com/get-memurai" -ForegroundColor Gray
Write-Host "  - Start all services:" -ForegroundColor Gray
Write-Host "        scripts\start.ps1" -ForegroundColor Gray
Write-Host "------------------------------------------------------------------" -ForegroundColor Cyan
