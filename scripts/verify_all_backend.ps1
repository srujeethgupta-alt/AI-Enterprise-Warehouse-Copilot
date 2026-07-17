$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { throw 'Backend is not set up. Run scripts\setup_backend.ps1 first.' }

$Checks = @(
    'verify_rag.py',
    'verify_smart_routing.py',
    'verify_streaming.py',
    'verify_evaluation.py'
)

foreach ($Check in $Checks) {
    Write-Host "Running $Check..."
    & $Python (Join-Path $ProjectRoot "backend\scripts\$Check")
    if ($LASTEXITCODE -ne 0) { throw "$Check failed with exit code $LASTEXITCODE" }
}
Write-Host 'All backend verification scripts passed.'
