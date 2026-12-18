@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\build-windows.ps1
if errorlevel 1 (
  echo BUILD FAILED. See the error above.
  pause
  exit /b 1
)
echo Installer ready in release folder.
pause
