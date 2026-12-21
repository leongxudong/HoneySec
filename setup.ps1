$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Invoke-Docker {
    & docker @args
    if ($LASTEXITCODE -ne 0) { throw "Docker command failed with exit code $LASTEXITCODE" }
}
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Install Docker Desktop with a Linux container engine and Compose v2 first."
}
$version = & docker version --format '{{.Server.Version}}'
if ($LASTEXITCODE -ne 0 -or [int]($version.Split('.')[0]) -lt 28) {
    throw "A running Docker Engine 28+ is required."
}
Invoke-Docker compose version
Invoke-Docker compose up -d --build --wait --wait-timeout 180
Invoke-Docker compose run --rm --build --no-deps -T selftest
Write-Host "HoneySec detected all three synthetic login attempts."
Write-Host "Dashboard: http://127.0.0.1:8088"
Write-Host "Stop: docker compose down (events preserved)."
