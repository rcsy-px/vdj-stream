@echo off
setlocal
cd /d "%~dp0"
set "chromiumMode=Default"
if /I "%~1"=="--no-chromium" set "chromiumMode=Disable"
if /I "%~1"=="--with-chromium" set "chromiumMode=Enable"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\setup-and-start.ps1" -ChromiumMode %chromiumMode%
if errorlevel 1 (
  echo.
  echo Setup or startup failed. See the error above.
  pause
)
