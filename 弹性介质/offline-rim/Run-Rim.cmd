@echo off
setlocal
cd /d "%~dp0"
set "RIM_PYTHON=%USERPROFILE%\.codex\runtimes\portal-rim\Scripts\python.exe"
if not exist "%RIM_PYTHON%" (
  echo Missing runtime. Run setup-runtime.ps1 first.
  exit /b 1
)
"%RIM_PYTHON%" -u run.py %*
exit /b %errorlevel%
