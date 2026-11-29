# ==============================================================================
# TamilVision AI - Windows Automated Container Deployment Script
# ==============================================================================

[CmdletBinding()]
param (
    [switch]$Build,
    [switch]$Down,
    [switch]$Status,
    [string]$ModelDir = "D:\TamilVision-AI-Data"
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ComposeFile = Join-Path $ScriptDir "docker-compose.yml"
$EnvFile = Join-Path $ScriptDir ".env.docker"

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "TamilVision AI - Production Container Deployment Orchestrator" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan

# Check Docker CLI
try {
    $null = Get-Command docker -ErrorAction Stop
} catch {
    Write-Host "[Error] Docker CLI is not installed or not found on PATH." -ForegroundColor Red
    Write-Host "Please install Docker Desktop or run in native Python/Vite mode." -ForegroundColor Yellow
    exit 1
}

if ($Down) {
    Write-Host "Stopping and tearing down TamilVision AI containers..." -ForegroundColor Yellow
    docker compose -f $ComposeFile --env-file $EnvFile down
    Write-Host "Teardown complete." -ForegroundColor Green
    exit 0
}

if ($Status) {
    Write-Host "Listing running container states..." -ForegroundColor Cyan
    docker compose -f $ComposeFile ps
    exit 0
}

# Verify storage directory
if (-not (Test-Path $ModelDir)) {
    Write-Host "[Warning] Model directory '$ModelDir' does not exist." -ForegroundColor Yellow
    Write-Host "Weights will fall back to container-internal default directory." -ForegroundColor Yellow
} else {
    Write-Host "[OK] Detected external model directory: $ModelDir" -ForegroundColor Green
    $env:MODEL_DATA_DIR = $ModelDir
}

$buildFlag = if ($Build) { "--build" } else { "" }

Write-Host "Launching containers (Frontend, Backend, PostgreSQL)..." -ForegroundColor Cyan
docker compose -f $ComposeFile --env-file $EnvFile up -d $buildFlag

Write-Host "`nWaiting for healthcheck validation..." -ForegroundColor Yellow
Start-Sleep -Seconds 8

# Poll Backend Health
$maxRetries = 10
$healthy = $false
for ($i = 1; $i -le $maxRetries; $i++) {
    try {
        $resp = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/health" -TimeoutSec 3 -ErrorAction Stop
        if ($resp.status -eq "ok") {
            $healthy = $true
            break
        }
    } catch {
        Write-Host "Waiting for backend startup... ($i/$maxRetries)"
        Start-Sleep -Seconds 3
    }
}

if ($healthy) {
    Write-Host "`n[SUCCESS] TamilVision AI Production Deployment Healthy!" -ForegroundColor Green
    Write-Host "   Frontend Application: http://localhost:80 (or http://localhost:5174)" -ForegroundColor Cyan
    Write-Host "   Backend API Swagger:  http://localhost:8000/docs" -ForegroundColor Cyan
    Write-Host "   Health Endpoint:      http://localhost:8000/api/v1/health" -ForegroundColor Cyan
} else {
    Write-Host "`n[Warning] Backend took longer than expected to initialize. Check logs with:" -ForegroundColor Yellow
    Write-Host "docker compose -f '$ComposeFile' logs backend" -ForegroundColor Gray
}
