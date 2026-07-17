$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { throw 'Backend is not set up. Run scripts\setup_backend.ps1 first.' }
& $Python -m uvicorn app.main:app --app-dir (Join-Path $ProjectRoot 'backend') --host 0.0.0.0 --port 8001 --reload
