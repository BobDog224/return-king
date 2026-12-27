@echo off
rem Start the CFDG local backend. Pass -Lan for LAN mode, e.g.:
rem   start-server.cmd -Lan
rem   start-server.cmd -Lan -AdvertiseHost 192.168.1.50
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-server.ps1" %*
if errorlevel 1 pause
