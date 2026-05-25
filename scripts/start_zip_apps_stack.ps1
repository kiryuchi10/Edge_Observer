#Requires -Version 5.1
<#
  Full zip-apps stack: unified :8000, webcam3d :8010/:5173, edge-agent :8020, KPI :5180
  Usage: .\scripts\start_zip_apps_stack.ps1 -OpenBrowser
#>
param([switch]$OpenBrowser)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot
$py = Join-Path $RepoRoot ".venv\Scripts\python.exe"

function Ensure-Port($port, $args, $label) {
    $c = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($c) { Write-Host "OK $label :$port"; return }
    Write-Host "Start $label :$port"
    Start-Process -FilePath $py -ArgumentList $args -WorkingDirectory $RepoRoot -WindowStyle Minimized
    Start-Sleep -Seconds 3
}

Ensure-Port 8000 @("$RepoRoot\scripts\start_unified_backend.py") "unified-backend"
Ensure-Port 8010 @("$RepoRoot\scripts\start_webcam3d_backend.py") "webcam3d-backend"
Ensure-Port 8020 @("$RepoRoot\scripts\start_edge_agent.py") "edge-agent"

$vite5173 = Join-Path $RepoRoot "frontend\webcam3d-dashboard\node_modules\.bin\vite.cmd"
if (-not (Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue)) {
    if (Test-Path $vite5173) {
        Start-Process -FilePath $vite5173 -ArgumentList @("dev","--host","127.0.0.1","--port","5173") `
            -WorkingDirectory (Join-Path $RepoRoot "frontend\webcam3d-dashboard") -WindowStyle Minimized
        Start-Sleep -Seconds 3
    }
}

Write-Host ""
Write-Host "=== ZIP Apps Stack ===" -ForegroundColor Cyan
Write-Host "  Webcam3D UI     http://127.0.0.1:5173/"
Write-Host "  Webcam3D API    http://127.0.0.1:8010/api/health"
Write-Host "  edge-agent      http://127.0.0.1:8020/docs"
Write-Host "  KPI webcam      http://127.0.0.1:5180/webcam-vision"
Write-Host "  Unified API     http://127.0.0.1:8000/docs"
Write-Host "  Registry        imports/zip-sources/README.md"

if ($OpenBrowser) {
    Start-Process "http://127.0.0.1:5173/"
    Start-Process "http://127.0.0.1:8010/docs"
}
