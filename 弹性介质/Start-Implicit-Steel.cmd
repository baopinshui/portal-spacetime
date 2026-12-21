@echo off
setlocal
set "RUNTIME=%USERPROFILE%\.codex\runtimes\portal-rim\Scripts"
set "ENTRY=%~dp0offline-rim\experiments\gel-steel-four\queue_ui.py"
if /i "%~1"=="plan" goto plan
if /i "%~1"=="monitor" goto monitor
start "" "%RUNTIME%\pythonw.exe" "%ENTRY%" start --steel
exit /b
:monitor
start "" "%RUNTIME%\pythonw.exe" "%ENTRY%" monitor --steel
exit /b
:plan
"%RUNTIME%\python.exe" "%ENTRY%" plan --steel
exit /b %errorlevel%
