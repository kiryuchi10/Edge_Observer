#Requires -Version 5.1
<#
  Full feature demonstration on unified backend :8000.
  Usage: .\scripts\demonstrate_all_features.ps1
         .\scripts\demonstrate_all_features.ps1 -OpenBrowser
#>
param([switch]$OpenBrowser)
$ErrorActionPreference = "Continue"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot
$py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$base = "http://127.0.0.1:8000"

function Step($n, $title) { Write-Host "`n=== [$n] $title ===" -ForegroundColor Cyan }
function Ok($m) { Write-Host "  [OK] $m" -ForegroundColor Green }
function Warn($m) { Write-Host "  [WARN] $m" -ForegroundColor Yellow }
function Fail($m) { Write-Host "  [FAIL] $m" -ForegroundColor Red }

Step 0 "Start stack"
& (Join-Path $RepoRoot "scripts\start_unified_demo.ps1")
Start-Sleep -Seconds 2

function Try-Get($path) {
    try { return Invoke-RestMethod "$base$path" -TimeoutSec 12 } catch { return $null }
}
function Try-Post($path, $body) {
    try {
        return Invoke-RestMethod "$base$path" -Method Post -Body ($body | ConvertTo-Json) -ContentType "application/json" -TimeoutSec 20
    } catch { return $null }
}

Step 1 "Platform + DB"
$h = Try-Get "/api/v1/health"
if ($h.status -eq "healthy") { Ok "Platform health" } else { Fail "Platform health" }
$dev = Try-Post "/api/v1/devices" @{ name = "demo-all-features"; device_type = "webcam"; status = "online" }
if ($dev.id) { Ok "Device POST id=$($dev.id)" } else { Warn "Device POST" }
$devs = Try-Get "/api/v1/devices"
Ok "Devices count: $($devs.Count)"

Step 2 "Skeleton demo + MCP"
$sk = Try-Get "/api/v1/demo/skeleton-demo"
if ($sk.joints) { Ok "Skeleton demo joints=$($sk.joints.Count)" } else { Warn "Skeleton demo" }
$mcp = Try-Get "/api/v1/mcp/capabilities"
if ($mcp.tools) { Ok "MCP tools=$($mcp.tools.Count)" } else { Warn "MCP" }

Step 3 "Edge vision (YOLO stub)"
$ml = Try-Get "/v1/vision/ml-status"
if ($ml.mode) { Ok "Vision mode=$($ml.mode)" } else { Fail "Vision ml-status" }

Step 4 "Mesh stitch + Vision3D pipeline"
$ms = Try-Post "/api/v1/mesh-stitch/demo" @{}
if ($ms.status) { Ok "Mesh-stitch demo views=$($ms.n_views)" } else { Warn "Mesh-stitch" }
$v3 = Try-Get "/api/v1/vision3d/health"
if ($v3.status) { Ok "Vision3D API $($v3.status)" } else { Warn "Vision3D" }

Step 5 "NeuralRecon webcam 3D API"
$pipe = Try-Get "/api/metrics/pipeline"
if ($pipe.stages) { Ok "Webcam pipeline stages=$($pipe.stages.Count)" } else { Warn "Webcam pipeline" }
$ws = Try-Post "/api/reconstruction/start" @{ scene_name = "demo-webcam"; n_views = 9 }
if ($ws.session_id) {
    Ok "Webcam session $($ws.session_id)"
    Start-Sleep -Seconds 2
    $wl = Try-Get "/api/reconstruction/$($ws.session_id)/logs"
    Ok "Webcam logs lines=$($wl.lines.Count)"
    Try-Post "/api/reconstruction/stop/$($ws.session_id)" @{} | Out-Null
} else { Warn "Webcam reconstruction start" }

Step 6 "NeuralRecon jobs dashboard API"
$jh = Try-Get "/api/health"
if ($jh.status -eq "ok") { Ok "Jobs health (unified)" } else { Warn "Jobs health" }
$job = Try-Post "/api/jobs" @{ name = "walkthrough-all"; input_path = "C:\nonexistent\stub"; description = "demo" }
if ($job.job_id) {
    Ok "Job created $($job.job_id)"
    Start-Sleep -Seconds 3
    $j2 = Try-Get "/api/jobs/$($job.job_id)"
    Ok "Job status=$($j2.status)"
} else { Warn "Job create" }

Step 7 "AIML modules (neuralrecon_aiml)"
$ai = Try-Get "/api/aiml/info"
if ($ai.modules) { Ok "AIML modules=$($ai.modules.Count)" } else { Warn "AIML info" }

Step 8 "Legacy AIML (NLP + RAG)"
$an = Try-Post "/analysis/text" @{ text = "Edge Observer full demo" }
if ($an.analysis) { Ok "NLP analysis" } else { Warn "NLP" }
$ch = Try-Post "/chat/" @{ query = "What is edge vision?" }
if ($ch.answer) { Ok "RAG chat" } else { Warn "Chat" }

Step 9 "Webcam3D unified routes"
$w = Try-Get "/api/health"
if ($w.features) { Ok "Webcam3D features: $($w.features -join ', ')" } else { Warn "Webcam3D health" }
$cube = Try-Post "/api/modeling/command" @{ command = "make cube size 1.2" }
if ($cube.primitive) { Ok "Modeling cube verts=$($cube.metrics.vertex_count)" } else { Warn "Modeling" }

Step 10 "Frontends"
@(
    @{ Name = "KPI / Edge Observer"; Url = "http://127.0.0.1:5180/" },
    @{ Name = "Webcam vision"; Url = "http://127.0.0.1:5180/webcam-vision" },
    @{ Name = "Webcam3D React"; Url = "http://127.0.0.1:5173/" },
    @{ Name = "NeuralRecon HTML"; Url = "http://127.0.0.1:8000/dashboards/neuralrecon_dashboard.html" },
    @{ Name = "Webcam3D NeuralRecon HTML"; Url = "http://127.0.0.1:8000/dashboards/neuralrecon_webcam_3d_dashboard.html" },
    @{ Name = "Vision3D MCP HTML"; Url = "http://127.0.0.1:8000/dashboards/vision3d_mcp_platform_dashboard.html" },
    @{ Name = "Swagger"; Url = "http://127.0.0.1:8000/docs" }
) | ForEach-Object {
    try {
        $r = Invoke-WebRequest $_.Url -UseBasicParsing -TimeoutSec 8
        Ok "$($_.Name) HTTP $($r.StatusCode)"
    } catch { Fail "$($_.Name) $($_.Url)" }
}

Write-Host "`n=== Demo URLs ===" -ForegroundColor Green
Write-Host "  Edge Observer     http://127.0.0.1:5180/"
Write-Host "  Webcam3D          http://127.0.0.1:5173/"
Write-Host "  NeuralRecon jobs  http://127.0.0.1:8000/dashboards/neuralrecon_dashboard.html"
Write-Host "  Webcam3D NR HTML   http://127.0.0.1:8000/dashboards/neuralrecon_webcam_3d_dashboard.html"
Write-Host "  API docs          http://127.0.0.1:8000/docs"

if ($OpenBrowser) {
    Start-Process "http://127.0.0.1:5180/"
    Start-Process "http://127.0.0.1:5173/"
    Start-Process "http://127.0.0.1:8000/dashboards/neuralrecon_dashboard.html"
    Start-Process "http://127.0.0.1:8000/docs"
}
