#Requires -Version 5.1
<#
  Webcam3D Dashboard: backend :8010 + Vite :5173 + optional MCP server
  Usage: .\scripts\start_webcam3d_demo.ps1
         .\scripts\start_webcam3d_demo.ps1 -OpenBrowser
#>
param([switch]$OpenBrowser)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "Missing .venv at repo root" }

function Ensure-Port($port, $startArgs, $label) {
    $conn = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($conn) {
        Write-Host "OK $label on :$port (PID $($conn.OwningProcess))"
        return
    }
    Write-Host "Starting $label on :$port ..."
    Start-Process -FilePath $py -ArgumentList $startArgs -WorkingDirectory $RepoRoot -WindowStyle Minimized
    Start-Sleep -Seconds 4
}

Ensure-Port 8010 @("$RepoRoot\scripts\start_webcam3d_backend.py") "webcam3d-backend"

$vite = Join-Path $RepoRoot "frontend\webcam3d-dashboard\node_modules\.bin\vite.cmd"
if (-not (Test-Path $vite)) {
    Write-Host "npm install (first time) ..."
    Push-Location (Join-Path $RepoRoot "frontend\webcam3d-dashboard")
    npm install --no-fund --no-audit 2>&1 | Select-Object -Last 5
    Pop-Location
    $vite = Join-Path $RepoRoot "frontend\webcam3d-dashboard\node_modules\.bin\vite.cmd"
}

$conn5173 = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue
if (-not $conn5173) {
    Write-Host "Starting Vite dashboard on :5173 ..."
    Start-Process -FilePath $vite -ArgumentList @("dev", "--host", "127.0.0.1", "--port", "5173") `
        -WorkingDirectory (Join-Path $RepoRoot "frontend\webcam3d-dashboard") -WindowStyle Minimized
    Start-Sleep -Seconds 4
} else {
    Write-Host "OK Vite on :5173"
}

Write-Host ""
Write-Host "=== Webcam3D Dashboard ===" -ForegroundColor Cyan
Write-Host "  UI       : http://127.0.0.1:5173/"
Write-Host "  API      : http://127.0.0.1:8010/api/health"
Write-Host "  Face mesh: POST /api/face-mesh/build-from-selection (needs :8010 only, not :8000)"
Write-Host "  Docs     : docs\webcam3d\MCP_3D_MODELING_COMMANDS.md"
Write-Host ""
Write-Host "Commands: make circle radius 2 | make cube size 1.5 | make sphere radius 1"

try {
    Invoke-RestMethod http://127.0.0.1:8010/api/health | ConvertTo-Json
    $r = Invoke-RestMethod http://127.0.0.1:8010/api/modeling/command -Method Post `
        -Body '{"command":"make cube size 1.2"}' -ContentType "application/json"
    Write-Host "Test cube: $($r.primitive) vertices=$($r.metrics.vertex_count)"
} catch {
    Write-Host "API check: $($_.Exception.Message)" -ForegroundColor Yellow
}

if ($OpenBrowser) { Start-Process "http://127.0.0.1:5173/" }
