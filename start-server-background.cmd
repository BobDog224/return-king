@echo off
rem Start the server detached (no console window; logs go to server\logs\stdout.log).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-server.ps1" -Hidden %*
if errorlevel 1 pause
