@echo off
setlocal
cd /d "%~dp0"
title Weyl - export current equatorial sections
"%USERPROFILE%\.codex\runtimes\portal-rim\Scripts\python.exe" -X utf8 -u "%~dp0equator.py" --open
if errorlevel 1 pause
