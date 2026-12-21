@echo off
setlocal
cd /d "%~dp0"
start "" "%USERPROFILE%\.codex\runtimes\portal-rim\Scripts\pythonw.exe" -X utf8 -c "from pathlib import Path; from planar_monitor import show; show(Path(Path('planar-latest.txt').read_text(encoding='utf-8-sig').strip()))"
