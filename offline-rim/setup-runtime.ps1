$ErrorActionPreference = 'Stop'
$rimRuntime = Join-Path $env:USERPROFILE '.codex/runtimes/portal-rim'
$rimBase = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
if (-not (Test-Path -LiteralPath $rimBase)) { throw 'Locate a Python 3.12 installation and update rimBase.' }
if (-not (Test-Path -LiteralPath (Join-Path $rimRuntime 'Scripts/python.exe'))) {
    & $rimBase -m venv $rimRuntime
    if ($LASTEXITCODE -ne 0) { throw 'venv creation failed' }
}
& (Join-Path $rimRuntime 'Scripts/python.exe') -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
