@echo off
title OpenJioSTB-Systemless
cd /d "%~dp0"

net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Requesting Administrator privileges for DHCP/DNS/NTP/TLS ports...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python 3.10+ not found in PATH.
    pause
    exit /b 1
)

python -c "import cryptography, PIL" >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing Python dependencies...
    python -m pip install -r requirements.txt
)

echo Starting OpenJioSTB-Systemless on http://127.0.0.1:8766 ...
start "" http://127.0.0.1:8766
python server.py
pause
