@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "HF_HOME=%~dp0.congcu\giong"
set "HF_HUB_DISABLE_SYMLINKS_WARNING=1"
set "HF_HUB_DISABLE_TELEMETRY=1"
set "GRADIO_ANALYTICS_ENABLED=False"
if not exist ".congcu\pixi.exe" (
  echo CHUA CAI DAT. Hay chay cai-dat.ps1 truoc.
  exit /b 9
)
".congcu\pixi.exe" run --frozen python congcu\chay.py %*
exit /b %ERRORLEVEL%
