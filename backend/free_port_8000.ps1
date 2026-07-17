$connections = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
if ($connections) {
  foreach ($connection in $connections) {
    try {
      Stop-Process -Id $connection.OwningProcess -Force
    } catch {}
  }
}
