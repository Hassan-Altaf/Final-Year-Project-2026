# =============================================================================
#  start.ps1 - start every microservice, each in its own window (with reload).
#  Use scripts\stop.ps1 to stop them, or just close the windows.
# =============================================================================
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

& "$PSScriptRoot\check-prereqs.ps1"

$venvPy = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    Write-Host "Virtualenv not found. Run scripts\setup.ps1 first." -ForegroundColor Yellow
    exit 1
}

# name, package, port  (mirrors libs/common constants)
$services = @(
    @{ name = 'gateway';              pkg = 'gateway';              port = 8000 },
    @{ name = 'auth-service';         pkg = 'auth_service';         port = 8001 },
    @{ name = 'rag-service';          pkg = 'rag_service';          port = 8002 },
    @{ name = 'conversation-service'; pkg = 'conversation_service'; port = 8003 },
    @{ name = 'complaint-service';    pkg = 'complaint_service';    port = 8004 },
    @{ name = 'geo-priority-service'; pkg = 'geo_priority_service'; port = 8005 },
    @{ name = 'notification-service'; pkg = 'notification_service'; port = 8006 }
)

Write-Host "Starting $($services.Count) services in separate windows ..." -ForegroundColor Cyan
foreach ($s in $services) {
    $svcDir = Join-Path $root "services\$($s.name)"
    $inner  = "`$Host.UI.RawUI.WindowTitle = '$($s.name)'; " +
              "`$env:PYTHONPATH = '$svcDir'; " +
              "& '$venvPy' -m uvicorn $($s.pkg).main:app --host 0.0.0.0 --port $($s.port) --reload"
    Start-Process powershell -ArgumentList '-NoExit', '-Command', $inner -WindowStyle Normal
    Write-Host ("  -> {0,-22} http://localhost:{1}" -f $s.name, $s.port) -ForegroundColor Green
    Start-Sleep -Milliseconds 400
}

Write-Host ""
Write-Host "Gateway:      http://localhost:8000"        -ForegroundColor Cyan
Write-Host "Gateway docs: http://localhost:8000/docs"   -ForegroundColor Cyan
Write-Host "Readiness:    http://localhost:8000/health/ready" -ForegroundColor Cyan
Write-Host "Stop all:     scripts\stop.ps1"             -ForegroundColor DarkGray
