Param(
  [switch]$SkipDocker
)

$ErrorActionPreference = "Stop"

function Step($msg) {
  Write-Host ""
  Write-Host "==> $msg"
}

Step "Backend tests"
python -m pytest backend/tests -q

Step "Backend python compile"
Get-ChildItem -LiteralPath "backend/app" -Filter "*.py" | ForEach-Object {
  python -m py_compile $_.FullName
}

Step "Frontend typecheck"
npm --prefix frontend run typecheck

Step "Frontend production build"
npm --prefix frontend run build

if (-not $SkipDocker) {
  Step "Docker compose availability check"
  docker compose version
}

Write-Host ""
Write-Host "Preflight checks completed."
