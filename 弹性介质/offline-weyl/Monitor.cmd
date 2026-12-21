@echo off
setlocal
cd /d "%~dp0"
start "" "%USERPROFILE%\.codex\runtimes\portal-rim\Scripts\pythonw.exe" -X utf8 -c "import pathlib,window; window.show(pathlib.Path(pathlib.Path('latest.txt').read_text(encoding='utf-8-sig').strip()),'')"
