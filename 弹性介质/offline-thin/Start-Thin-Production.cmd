@echo off
call "%~dp0Start-Thin-Center.cmd" --mode production %*
exit /b %errorlevel%
