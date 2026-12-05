@echo off
setlocal
set "THIN_PYTHON=%USERPROFILE%\.codex\runtimes\portal-rim\Scripts\python.exe"
if not exist "%~dp0thin.dll" (
    "%THIN_PYTHON%" "%~dp0build.py"
    if errorlevel 1 exit /b 1
)
"%THIN_PYTHON%" -u "%~dp0batch.py" %*
exit /b %errorlevel%
