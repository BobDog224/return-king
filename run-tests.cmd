@echo off
cd /d "%~dp0"
python -m unittest discover -s server\tests -v
if errorlevel 1 (
  echo.
  echo Tests FAILED
  pause
  exit /b 1
)
echo.
echo All tests passed.
