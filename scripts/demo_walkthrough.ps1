#Requires -Version 5.1
<#
  Full-stack demo walkthrough: DB check → Backend API → Frontend static servers.
  Usage: .\scripts\demo_walkthrough.ps1
         .\scripts\demo_walkthrough.ps1 -SkipFrontend
         .\scripts\demo_walkthrough.ps1 -OpenBrowser
#>
param(
    [switch]$SkipFrontend,
    [switch]$OpenBrowser,
    [switch]$StartBackend
)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$base = "http://127.0.0.1:8000"

function Step($n, $title) {
    Write-Host ""
    Write-Host "========== Part $n : $title ==========" -ForegroundColor Cyan
}

function Wait-Key {
    Write-Host "Press Enter to continue..." -ForegroundColor DarkGray
    Read-Host | Out-Null
}

Step 0 "Prepare"
Write-Host "Repo: $RepoRoot"
Write-Host "Guide: docs\plans\DEMO_WALKTHROUGH.md"
if (-not (Test-Path $py)) { throw "Missing .venv — run: python -m venv .venv && pip install -r requirements.txt" }
Wait-Key

Step 1 "Database (SQLite)"
$db = Join-Path $RepoRoot "backend\data\backend.db"
if (Test-Path $db) {
    $size = (Get-Item $db).Length
    Write-Host "OK backend.db exists ($size bytes) at backend\data\"
} else {
    Write-Host "backend.db will be created on first server start."
}
Wait-Key

Step 2 "Backend API"
$conn = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if (-not $conn -or $StartBackend) {
    if ($conn) {
        Write-Host "Stopping existing process on :8000 ..."
        Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
    }
    $env:PAPERS_ROOT = Join-Path $RepoRoot "papers"
    $env:MCP_PHASE = "mid"
    $env:GTM_PHASE = "mid"
    Write-Host "Starting backend (background) ..."
    Start-Process -FilePath $py -ArgumentList @("$RepoRoot\scripts\start_unified_backend.py") `
        -WorkingDirectory $RepoRoot -WindowStyle Minimized
    Start-Sleep -Seconds 4
} else {
    Write-Host "Backend already listening on :8000 (PID $($conn.OwningProcess))"
}

Write-Host "`n2-1 GET / (root map)"
(Invoke-RestMethod "$base/").GetEnumerator() | ForEach-Object { Write-Host "  $($_.Key) -> $($_.Value)" }

Write-Host "`n2-2 GET /api/v1/health"
Invoke-RestMethod "$base/api/v1/health" | ConvertTo-Json

Write-Host "`n2-3 POST /api/v1/devices (DB write)"
$body = '{"name":"walkthrough-cam","device_type":"webcam","status":"online"}'
try {
    $dev = Invoke-RestMethod "$base/api/v1/devices" -Method Post -Body $body -ContentType "application/json"
    Write-Host "Created device id=$($dev.id)"
} catch {
    Write-Host "Device create skipped or failed: $($_.Exception.Message)"
}
Write-Host "Device list:"
(Invoke-RestMethod "$base/api/v1/devices") | Select-Object -First 3 id, name, status | Format-Table

Wait-Key

Write-Host "`n2-4 GET /api/v1/demo/skeleton-demo"
Invoke-RestMethod "$base/api/v1/demo/skeleton-demo" | ConvertTo-Json -Depth 3

Write-Host "`n2-5 GTM email sequence preview"
Invoke-RestMethod "$base/api/v1/gtm/email-sequences/preview" -Method Post `
    -Body '{"lead_id":"walk","sequence_type":"cold_outreach"}' -ContentType "application/json" |
    Select-Object lead_id, sequence_type, @{n='steps';e={$_.steps.Count}} | Format-List

Write-Host "`n2-6 MCP capabilities + figma stub"
Invoke-RestMethod "$base/api/v1/mcp/capabilities" | ConvertTo-Json
Invoke-RestMethod "$base/api/v1/mcp" -Method Post -ContentType "application/json" `
    -Body '{"jsonrpc":"2.0","method":"figma/generate-design","params":{"inspection_result":{"device_id":"d1","pass_fail":"PASS"}},"id":1}' |
    ConvertTo-Json -Depth 4

Wait-Key

Write-Host "`n2-7 Legacy MVP (/healthz, /analysis, /chat)"
try {
    Invoke-RestMethod "$base/healthz" | ConvertTo-Json
    Invoke-RestMethod "$base/analysis/text" -Method Post `
        -Body '{"text":"demo walkthrough"}' -ContentType "application/json" | ConvertTo-Json -Depth 3
    Invoke-RestMethod "$base/chat/" -Method Post `
        -Body '{"query":"demo inspection"}' -ContentType "application/json" | Select-Object status, @{n='answer';e={$_.answer.Substring(0,[Math]::Min(80,$_.answer.Length))}} | Format-List
} catch {
    Write-Host "Legacy MVP error: $($_.Exception.Message)" -ForegroundColor Yellow
}

Wait-Key

if (-not $SkipFrontend) {
    Step 3 "Frontend (static dist)"
    $frontends = @(
        @{ Name = "SmartPick"; Path = "frontend\smartpick-dashboard\dist"; Port = 4173 },
        @{ Name = "KPI"; Path = "frontend\kpi-dashboard\dist"; Port = 4174 },
        @{ Name = "Skeleton"; Path = "frontend\skeleton-viewer\dist"; Port = 4175 }
    )
    foreach ($f in $frontends) {
        $dir = Join-Path $RepoRoot $f.Path
        if (-not (Test-Path (Join-Path $dir "index.html"))) {
            Write-Host "SKIP $($f.Name) — no dist at $($f.Path)" -ForegroundColor Yellow
            continue
        }
        $busy = Get-NetTCPConnection -LocalPort $f.Port -State Listen -ErrorAction SilentlyContinue
        if ($busy) {
            Write-Host "$($f.Name) already on :$($f.Port)"
        } else {
            Start-Process -FilePath $py -ArgumentList @("-m", "http.server", "$($f.Port)", "--bind", "127.0.0.1") `
                -WorkingDirectory $dir -WindowStyle Minimized
            Write-Host "Started $($f.Name) -> http://127.0.0.1:$($f.Port)/"
        }
    }
    Wait-Key
}

Step 4 "Automated tests"
Push-Location (Join-Path $RepoRoot "backend")
$env:PYTHONPATH = (Resolve-Path .).Path
& $py -m pytest tests\test_mcp_early.py tests\test_gtm_facade.py -v --tb=line 2>&1 | Select-Object -Last 15
Pop-Location

Step 5 "URLs to open in browser"
Write-Host "  Backend Swagger : $base/docs"
Write-Host "  SmartPick       : http://127.0.0.1:4173/"
Write-Host "  KPI dashboard   : http://127.0.0.1:4174/"
Write-Host "  Skeleton viewer : http://127.0.0.1:4175/"
Write-Host "  Full guide      : docs\plans\DEMO_WALKTHROUGH.md"

if ($OpenBrowser) {
    Start-Process "$base/docs"
    Start-Process "http://127.0.0.1:4173/"
}

Write-Host ""
Write-Host "Walkthrough complete. Stop servers with Ctrl+C in their windows or:" -ForegroundColor Green
Write-Host "  Get-NetTCPConnection -LocalPort 8000,4173,4174,4175 | % { Stop-Process -Id `$_.OwningProcess -Force }"
