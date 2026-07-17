$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Push-Location (Join-Path $ProjectRoot 'frontend')
try {
    npm start -- --host 0.0.0.0 --port 4200
} finally {
    Pop-Location
}
