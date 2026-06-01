#Requires -Version 5.1
<#
  App UI feature walkthrough — pages, dashboards, and React surfaces only.
  Does NOT probe REST/API endpoints (no health checks, no POST /api/*).

  Usage: .\scripts\demonstrate_all_features.ps1
         .\scripts\demonstrate_all_features.ps1 -OpenBrowser
#>
param([switch]$OpenBrowser)
$ErrorActionPreference = "Continue"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

function Step($n, $title) { Write-Host "`n=== [$n] $title ===" -ForegroundColor Cyan }
function Ok($m) { Write-Host "  [OK] $m" -ForegroundColor Green }
function Warn($m) { Write-Host "  [WARN] $m" -ForegroundColor Yellow }
function Fail($m) { Write-Host "  [FAIL] $m" -ForegroundColor Red }

function Test-Page {
    param(
        [string]$Name,
        [string]$Url,
        [string[]]$MustContain = @()
    )
    try {
        $r = Invoke-WebRequest $Url -UseBasicParsing -TimeoutSec 12
        if ($r.StatusCode -ne 200) {
            Fail "$Name HTTP $($r.StatusCode) $Url"
            return $false
        }
        $body = $r.Content
        $missing = @($MustContain | Where-Object { $body -notmatch [regex]::Escape($_) })
        if ($missing.Count -gt 0) {
            Fail "$Name missing UI: $($missing -join ', ') — $Url"
            return $false
        }
        if ($MustContain.Count -gt 0) {
            Ok "$Name UI verified ($($MustContain -join ', '))"
        } else {
            Ok "$Name HTTP 200"
        }
        return $true
    } catch {
        Fail "$Name $($_.Exception.Message) — $Url"
        return $false
    }
}

function Test-PortUp($port) {
    $c = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    return [bool]$c
}

Step 0 "Start app stack (backend + frontends)"
& (Join-Path $RepoRoot "scripts\start_unified_demo.ps1")
Start-Sleep -Seconds 3

$pass = 0
$fail = 0
function Record($ok) { if ($ok) { $script:pass++ } else { $script:fail++ } }

Step 1 "Dev servers listening"
foreach ($p in @(8000, 5173, 5180)) {
    if (Test-PortUp $p) { Ok "Port :$p listening"; Record $true }
    else { Warn "Port :$p not up"; Record $false }
}

Step 2 "Recon3D React app (:5173) — shell + built bundle strings"
Record (Test-Page "Vite shell" "http://127.0.0.1:5173/" @("id=`"root`""))
$distJs = Get-ChildItem (Join-Path $RepoRoot "frontend\dist\assets\index-*.js") -ErrorAction SilentlyContinue | Select-Object -First 1
if ($distJs) {
    $js = Get-Content $distJs.FullName -Raw -ErrorAction SilentlyContinue
    foreach ($needle in @("Recon3D", "3D Recon", "Legacy dashboard", "Pipeline log")) {
        if ($js -match [regex]::Escape($needle)) { Ok "Bundle contains '$needle'"; Record $true }
        else { Warn "Bundle missing '$needle' (run: cd frontend; npm run build)"; Record $false }
    }
} else {
    Warn "No frontend/dist build — run: cd frontend; npm run build"
    Record $false
}

Step 3 "Recon3D static mockup (reference dashboard)"
Record (Test-Page "Recon3D mockup" "http://127.0.0.1:8000/dashboards/recon3d_dashboard_preview.html" @(
    "Recon3D", "Connections", "Pipeline log", "Detections", "Meshes", "Start"
))

Step 4 "Optional legacy HTML dashboards (if present under reference-dashboards/)"
$refDir = Join-Path $RepoRoot "frontend\reference-dashboards"
Get-ChildItem $refDir -Filter "*.html" -ErrorAction SilentlyContinue | ForEach-Object {
    $name = $_.BaseName
    Record (Test-Page "Reference $name" "http://127.0.0.1:8000/dashboards/$($_.Name)" @())
}
if (-not (Get-ChildItem $refDir -Filter "*.html" -ErrorAction SilentlyContinue)) {
    Warn "No reference HTML in frontend/reference-dashboards/"
    Record $false
}

Step 5 "Edge Observer / KPI app (:5180) — optional second frontend"
if (Test-PortUp 5180) {
    Record (Test-Page "KPI index" "http://127.0.0.1:5180/" @())
    Record (Test-Page "Webcam vision route" "http://127.0.0.1:5180/webcam-vision" @())
} else {
    Warn "KPI :5180 not running — start: cd frontend/kpi-dashboard; npm run preview"
    Record $false
}

Step 6 "Legacy Webcam3D React sidebar pages (source inventory)"
$legacyPages = @(
    "frontend/src/pages/Dashboard.tsx",
    "frontend/src/pages/EdgeObserverWorkbench.tsx",
    "frontend/src/pages/MeshPipelinePage.tsx"
)
foreach ($rel in $legacyPages) {
    $path = Join-Path $RepoRoot $rel
    if (Test-Path $path) { Ok "Legacy page present: $rel"; Record $true }
    else { Fail "Missing: $rel"; Record $false }
}

Step 7 "Recon3D component tree"
@(
    "frontend/src/components/recon/Recon3dDashboard.tsx",
    "frontend/src/components/recon/MeshViewport.tsx",
    "frontend/src/pages/ReconPipelinePage.tsx",
    "frontend/src/stores/reconPipelineStore.ts",
    "frontend/src/hooks/useWebcamStream.ts",
    "frontend/src/hooks/useMeshSocket.ts"
) | ForEach-Object {
    $path = Join-Path $RepoRoot $_
    if (Test-Path $path) { Ok "Recon UI: $_"; Record $true }
    else { Fail "Missing: $_"; Record $false }
}

Write-Host "`n=== App feature URLs (open in browser) ===" -ForegroundColor Green
Write-Host "  Recon3D (live React)     http://127.0.0.1:5173/          → tab '3D Recon (new)'"
Write-Host "  Legacy Webcam3D          http://127.0.0.1:5173/          → tab 'Legacy dashboard'"
Write-Host "  Recon3D mockup           http://127.0.0.1:8000/dashboards/recon3d_dashboard_preview.html"
Write-Host "  Edge Observer KPI        http://127.0.0.1:5180/  (optional)"

Write-Host "`n=== Summary ===" -ForegroundColor $(if ($fail -eq 0) { "Green" } else { "Yellow" })
Write-Host "  Passed: $pass  Failed/Warn: $fail"

if ($OpenBrowser) {
    Start-Process "http://127.0.0.1:5173/"
    Start-Process "http://127.0.0.1:8000/dashboards/recon3d_dashboard_preview.html"
    Start-Process "http://127.0.0.1:5180/"
}

if ($fail -gt 0) { exit 1 }
