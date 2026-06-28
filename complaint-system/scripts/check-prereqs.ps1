# =============================================================================
#  check-prereqs.ps1 - detect local prerequisites and print friendly guidance.
#  Informational only: always exits 0 so callers (start.ps1) can decide.
# =============================================================================
$ErrorActionPreference = 'SilentlyContinue'
$root = Split-Path $PSScriptRoot -Parent

function Test-Listening($port) {
    try { if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction Stop) { return $true } } catch { }
    return $false
}
function Cmd-Source($name) { try { (Get-Command $name -ErrorAction Stop).Source } catch { $null } }

Write-Host ""
Write-Host "Prerequisite check" -ForegroundColor Cyan
Write-Host "==================" -ForegroundColor Cyan

# --- Python ---
$py = Cmd-Source 'python'
if ($py) {
    $pyV = (python --version 2>$null)
    Write-Host ("  Python              OK    {0}" -f $pyV) -ForegroundColor Green
} else {
    Write-Host "  Python              MISSING  - install Python 3.11+ from https://www.python.org/downloads/" -ForegroundColor Red
}

# --- Node (for the Phase 1 frontend) ---
$node = Cmd-Source 'node'
if ($node) { Write-Host ("  Node.js             OK    {0}" -f (node --version 2>$null)) -ForegroundColor Green }
else { Write-Host "  Node.js             (needed in Phase 1) - https://nodejs.org/" -ForegroundColor Yellow }

# --- Virtualenv ---
$venvPy = Join-Path $root ".venv\Scripts\python.exe"
if (Test-Path $venvPy) { Write-Host "  Virtualenv (.venv)  OK" -ForegroundColor Green }
else { Write-Host "  Virtualenv (.venv)  MISSING  - run scripts\setup.ps1" -ForegroundColor Yellow }

# --- PostgreSQL ---
$pgPort = Test-Listening 5432
$pgSvc  = Get-Service | Where-Object { $_.Name -match 'postgre' } | Select-Object -First 1
if ($pgPort) {
    Write-Host "  PostgreSQL :5432    OK    listening" -ForegroundColor Green
} elseif ($pgSvc) {
    Write-Host ("  PostgreSQL          INSTALLED but service '{0}' is {1}" -f $pgSvc.Name, $pgSvc.Status) -ForegroundColor Yellow
} else {
    Write-Host "  PostgreSQL :5432    MISSING" -ForegroundColor Red
    Write-Host "      Install from https://www.postgresql.org/download/windows/ then run scripts\setup.ps1." -ForegroundColor DarkGray
}

# --- Redis / Memurai ---
$rdPort = Test-Listening 6379
$rdSvc  = Get-Service | Where-Object { $_.Name -match 'memurai|redis' } | Select-Object -First 1
if ($rdPort) {
    Write-Host "  Redis :6379         OK    listening" -ForegroundColor Green
} elseif ($rdSvc) {
    Write-Host ("  Redis               INSTALLED but service '{0}' is {1}" -f $rdSvc.Name, $rdSvc.Status) -ForegroundColor Yellow
} else {
    Write-Host "  Redis :6379         MISSING" -ForegroundColor Red
    Write-Host "      Recommended (Windows): install Memurai Developer (free, native Redis-compatible)" -ForegroundColor DarkGray
    Write-Host "        https://www.memurai.com/get-memurai  - installs as an auto-start Windows service." -ForegroundColor DarkGray
    Write-Host "      Alternative: Redis on WSL2 Ubuntu  ->  sudo apt install redis-server" -ForegroundColor DarkGray
}

Write-Host ""
Write-Host "Note: services boot even if Postgres/Redis are down (they report 'degraded'" -ForegroundColor DarkGray
Write-Host "on GET /health/ready until both are available)." -ForegroundColor DarkGray
Write-Host ""
exit 0
