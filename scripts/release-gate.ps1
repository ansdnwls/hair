Param(
  [string]$ApiBase = "http://localhost:8000",
  [string]$Email = "owner@seed.salon",
  [string]$Password = "Passw0rd!",
  [switch]$SkipDockerComposeUp
)

$ErrorActionPreference = "Stop"

Write-Host "==> Preflight checks"
powershell -ExecutionPolicy Bypass -File scripts/preflight.ps1 -SkipDocker
if ($LASTEXITCODE -ne 0) {
  throw "Preflight failed with exit code $LASTEXITCODE"
}

if (-not $SkipDockerComposeUp) {
  Write-Host "==> Start docker compose"
  docker compose -f infra/docker-compose.yml up --build -d
}

Write-Host "==> Wait for backend health"
$healthy = $false
for ($i = 0; $i -lt 30; $i++) {
  try {
    Invoke-WebRequest -UseBasicParsing -Uri "$ApiBase/health" | Out-Null
    $healthy = $true
    break
  } catch {
    Start-Sleep -Seconds 2
  }
}

if (-not $healthy) {
  throw "Backend health check failed at $ApiBase/health"
}

Write-Host "==> Runtime smoke checks"
powershell -ExecutionPolicy Bypass -File scripts/runtime-smoke.ps1 -ApiBase $ApiBase -Email $Email -Password $Password
if ($LASTEXITCODE -ne 0) {
  throw "Runtime smoke failed with exit code $LASTEXITCODE"
}

Write-Host ""
Write-Host "Release gate completed successfully."
