# Steam Analytics: starts the complete application on Windows PowerShell.
# Docker Desktop must be installed and running before executing this file.
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "Docker not found. Install and start Docker Desktop first." -ForegroundColor Red
    exit 1
}

docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Docker Engine is not running. Start Docker Desktop." -ForegroundColor Red
    exit 1
}

if (-not (Test-Path -LiteralPath ".env")) {
    # Generate a random local database password, avoiding hardcoded credentials.
    $bytes = New-Object byte[] 24
    $generator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $generator.GetBytes($bytes) } finally { $generator.Dispose() }
    $password = ([System.BitConverter]::ToString($bytes)).Replace("-", "").ToLowerInvariant()
    $content = "DB_NAME=steam_analytics`nDB_USER=steam_user`nDB_PASSWORD=$password`n"
    $encoding = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText((Join-Path $PSScriptRoot ".env"), $content, $encoding)
    Write-Host "Created .env with a random password. Do not share this file." -ForegroundColor Green
}

Write-Host "Building and starting Steam Analytics..." -ForegroundColor Cyan
docker compose up --build -d
if ($LASTEXITCODE -ne 0) {
    Write-Host "Start failed. Check: docker compose logs --tail=100" -ForegroundColor Red
    exit $LASTEXITCODE
}

docker compose ps
Write-Host "Streamlit: http://localhost:8501" -ForegroundColor Green
Write-Host "FastAPI docs: http://localhost:8000/docs" -ForegroundColor Green
Write-Host "If services are still starting, check: docker compose ps" -ForegroundColor Yellow
