#Requires -Version 5.1
<#
  Single-backend demo: ONE Python process on :8000 (platform + vision + webcam3d + MCP + legacy AIML).
  Frontends: KPI :5180, Webcam3D :5173

  Usage: .\scripts\start_unified_demo.ps1
         .\scripts\start_unified_demo.ps1 -OpenBrowser
#>
param([switch]$OpenBrowser)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "Missing .venv — run: python -m venv .venv; pip install -r requirements.txt" }

# edge_agent import path (apps.edge_agent)
if (-not (Test-Path (Join-Path $RepoRoot "apps\edge_agent"))) {
    cmd /c mklink /J "$RepoRoot\apps\edge_agent" "$RepoRoot\apps\edge-agent" | Out-Null
}

function Ensure-Port($port, $script, $label) {
    $c = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($c) {
        Write-Host "OK $label on :$port (PID $($c.OwningProcess))"
        return
    }
    Write-Host "Starting $label on :$port ..."
    $env:PAPERS_ROOT = Join-Path $RepoRoot "papers"
    $env:MCP_PHASE = "mid"
    $env:GTM_PHASE = "mid"
    Start-Process -FilePath $py -ArgumentList @($script) -WorkingDirectory $RepoRoot -WindowStyle Minimized
    Start-Sleep -Seconds 5
}

Ensure-Port 8000 (Join-Path $RepoRoot "scripts\start_unified_backend.py") "unified-backend"

$vite5173 = Join-Path $RepoRoot "frontend\webcam3d-dashboard\node_modules\.bin\vite.cmd"
if (-not (Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue)) {
    if (Test-Path $vite5173) {
        Start-Process -FilePath $vite5173 -ArgumentList @("dev", "--host", "127.0.0.1", "--port", "5173") `
            -WorkingDirectory (Join-Path $RepoRoot "frontend\webcam3d-dashboard") -WindowStyle Minimized
        Start-Sleep -Seconds 3
    }
}

$vite5180 = Join-Path $RepoRoot "frontend\kpi-dashboard\node_modules\.bin\vite.cmd"
if (-not (Get-NetTCPConnection -LocalPort 5180 -State Listen -ErrorAction SilentlyContinue)) {
    if (Test-Path $vite5180) {
        Start-Process -FilePath $vite5180 -ArgumentList @("preview", "--config", "vite.config.mjs", "--host", "127.0.0.1", "--port", "5180") `
            -WorkingDirectory (Join-Path $RepoRoot "frontend\kpi-dashboard") -WindowStyle Minimized
        Start-Sleep -Seconds 3
    }
}

Write-Host ""
Write-Host "=== Unified single-backend demo ===" -ForegroundColor Green
Write-Host "  ONE backend (all modules)  http://127.0.0.1:8000/docs"
Write-Host "  NeuralRecon dashboard      http://127.0.0.1:8000/dashboards/neuralrecon_dashboard.html"
Write-Host "  Vision3D MCP reference     http://127.0.0.1:8000/dashboards/vision3d_mcp_platform_dashboard.html"
Write-Host "  Edge Observer / KPI        http://127.0.0.1:5180/"
Write-Host "  Webcam vision              http://127.0.0.1:5180/webcam-vision"
Write-Host "  Webcam3D dashboard         http://127.0.0.1:5173/"
Write-Host "  SQLite DB                  backend\data\backend.db"
Write-Host ""
Write-Host "No separate :8010 or :8020 required."
Write-Host "Integration test: .\.venv\Scripts\python.exe .\scripts\demo_fullstack_integration.py"

try {
    $h = Invoke-RestMethod http://127.0.0.1:8000/api/v1/health -TimeoutSec 8
    $w = Invoke-RestMethod http://127.0.0.1:8000/api/health -TimeoutSec 8
    $v = Invoke-RestMethod http://127.0.0.1:8000/v1/vision/ml-status -TimeoutSec 8
    Write-Host "Health: $($h.status) | Webcam3D: $($w.status) | Vision: $($v.mode)"
} catch {
    Write-Host "API check: $($_.Exception.Message)" -ForegroundColor Yellow
}

if ($OpenBrowser) {
    Start-Process "http://127.0.0.1:5180/"
    Start-Process "http://127.0.0.1:5173/"
    Start-Process "http://127.0.0.1:8000/docs"
    Start-Process "http://127.0.0.1:8000/dashboards/neuralrecon_dashboard.html"
}
