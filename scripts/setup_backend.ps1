$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'

if (-not (Test-Path $Python)) {
    Write-Host 'Creating Python virtual environment...'
    py -3.12 -m venv (Join-Path $ProjectRoot '.venv')
}

Write-Host 'Installing backend dependencies...'
& $Python -m pip install --upgrade pip
& $Python -m pip install -r (Join-Path $ProjectRoot 'backend\requirements.txt')
Write-Host 'Backend setup complete.'
