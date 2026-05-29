# Point this repo at scripts/git-hooks (5 MiB pre-commit guard).
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path $PSScriptRoot -Parent
if (-not (Test-Path (Join-Path $repoRoot ".git"))) {
    throw "Not a git repository: $repoRoot"
}
Set-Location $repoRoot
git config core.hooksPath scripts/git-hooks
Write-Host "Installed git hooksPath -> scripts/git-hooks (5 MiB max per staged file)"
Write-Host "Test: stage a large file and run git commit — commit should be rejected."
