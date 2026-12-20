@echo off
cd /d "%~dp0"
start "CareerPilot API" cmd /k start_backend.bat
start "CareerPilot UI" cmd /k start_frontend.bat
