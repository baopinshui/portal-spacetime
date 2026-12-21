@echo off
setlocal
cd /d "%~dp0"
title Weyl - export 2D steel preview
"%USERPROFILE%\.codex\runtimes\portal-rim\Scripts\python.exe" -X utf8 -u "%~dp0planar_preview.py" --open
if errorlevel 1 pause
