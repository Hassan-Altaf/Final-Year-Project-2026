# =============================================================================
#  stop.ps1 - stop any service listening on the project's ports (8000-8006).
# =============================================================================
$ErrorActionPreference = 'SilentlyContinue'

$ports = 8000, 8001, 8002, 8003, 8004, 8005, 8006
$stopped = 0
foreach ($port in $ports) {
    $conns = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
    foreach ($conn in $conns) {
        $procId = $conn.OwningProcess
        if ($procId) {
            $name = (Get-Process -Id $procId -ErrorAction SilentlyContinue).ProcessName
            Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
            Write-Host ("Stopped {0} (PID {1}) on port {2}" -f $name, $procId, $port) -ForegroundColor Yellow
            $stopped++
        }
    }
}
if ($stopped -eq 0) { Write-Host "No services were running on ports 8000-8006." -ForegroundColor DarkGray }
else { Write-Host "Stopped $stopped process(es)." -ForegroundColor Green }
