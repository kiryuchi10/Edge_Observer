#Requires -Version 5.1
<#
  Realtime webcam demo: edge-agent :8020 + unified backend :8000 + Vite :5180
  Usage: .\scripts\start_realtime_vision.ps1
         .\scripts\start_realtime_vision.ps1 -OpenBrowser
#>
param([switch]$OpenBrowser)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "Missing .venv — run: python -m venv .venv && pip install -r requirements.txt" }

function Ensure-Port($port, $startScript, $label) {
    $conn = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($conn) {
        Write-Host "OK $label already on :$port (PID $($conn.OwningProcess))"
        return
    }
    Write-Host "Starting $label on :$port ..."
    Start-Process -FilePath $py -ArgumentList @($startScript) -WorkingDirectory $RepoRoot -WindowStyle Minimized
    Start-Sleep -Seconds 3
}

Ensure-Port 8000 (Join-Path $RepoRoot "scripts\start_unified_backend.py") "unified backend"
Ensure-Port 8020 (Join-Path $RepoRoot "scripts\start_edge_agent.py") "edge-agent"

$vite = Join-Path $RepoRoot "frontend\kpi-dashboard\node_modules\.bin\vite.cmd"
if (-not (Test-Path $vite)) { throw "Missing vite — cd frontend/kpi-dashboard && npm install" }

$conn5180 = Get-NetTCPConnection -LocalPort 5180 -State Listen -ErrorAction SilentlyContinue
if (-not $conn5180) {
    Write-Host "Starting Vite preview on :5180 (proxies /v1 -> 8020, /api/v1 -> 8000) ..."
    Start-Process -FilePath $vite -ArgumentList @("preview", "--config", "vite.config.mjs", "--host", "127.0.0.1", "--port", "5180") `
        -WorkingDirectory (Join-Path $RepoRoot "frontend\kpi-dashboard") -WindowStyle Minimized
    Start-Sleep -Seconds 3
} else {
    Write-Host "OK Vite already on :5180"
}

Write-Host ""
Write-Host "=== Realtime vision demo ===" -ForegroundColor Cyan
Write-Host "  Webcam page : http://127.0.0.1:5180/webcam-vision"
Write-Host "  KPI home    : http://127.0.0.1:5180/"
Write-Host "  edge-agent  : http://127.0.0.1:8020/docs"
Write-Host "  backend     : http://127.0.0.1:8000/docs"
Write-Host ""
Write-Host "Do NOT use python http.server on :4174 for webcam — POST /v1/* returns 501." -ForegroundColor Yellow

try {
    $ml = Invoke-RestMethod http://127.0.0.1:8020/v1/vision/ml-status
    Write-Host "ML status: YOLO=$($ml.yolo_ultralytics) MaskRCNN=$($ml.torchvision_mask_rcnn) mode=$($ml.mode)"
} catch {
    Write-Host "edge-agent ml-status failed: $($_.Exception.Message)" -ForegroundColor Red
}

if ($OpenBrowser) {
    Start-Process "http://127.0.0.1:5180/webcam-vision"
}
