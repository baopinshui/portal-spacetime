@echo off
setlocal
set "RUNTIME=%USERPROFILE%\.codex\runtimes\portal-rim\Scripts"
set "ENTRY=%~dp0offline-rim\experiments\gel-steel-four\queue_ui.py"
if /i "%~1"=="plan" ("%RUNTIME%\python.exe" "%ENTRY%" plan & exit /b)
if /i "%~1"=="monitor" (start "" "%RUNTIME%\pythonw.exe" "%ENTRY%" monitor & exit /b)
start "" "%RUNTIME%\pythonw.exe" "%ENTRY%" start
