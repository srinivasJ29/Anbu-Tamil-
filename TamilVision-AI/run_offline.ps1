# TamilVision AI Standalone Offline Launcher (PowerShell)
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "TamilVision AI - Standalone Offline Portable Launcher" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
    Write-Host "[Error] Python 3 was not found on PATH." -ForegroundColor Red
    pause
    exit 1
}

Write-Host "Starting TamilVision AI standalone server on http://localhost:8000..." -ForegroundColor Green
python server_standalone.py
