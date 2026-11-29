@echo off
title TamilVision AI - Standalone Offline Edition
cd /d "%~dp0"

echo ======================================================================
echo TamilVision AI - Standalone Offline Portable Launcher
echo ======================================================================

set PYTHON_CMD=python
where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [Error] Python 3 is not found in system PATH.
    echo Please ensure Python 3.10+ is installed on this machine.
    pause
    exit /b 1
)

echo Starting TamilVision AI unified offline server...
%PYTHON_CMD% server_standalone.py
pause
