param([string]$Results)
$ErrorActionPreference='Stop'
if (-not $Results) {
    $Results=(Get-Content -LiteralPath (Join-Path $PSScriptRoot 'latest.txt') -Raw -Encoding UTF8).Trim()
}
$folder=Join-Path $Results 'steel'
if (-not (Test-Path -LiteralPath (Join-Path $folder 'steel-handoff.h5'))) {throw 'No verified steel handoff'}
if (Test-Path -LiteralPath (Join-Path $folder 'summary.json')) {throw 'This run has already terminated'}
$token=[Guid]::NewGuid().ToString('N')
$id='Local\Weyl_implicit_'+$token
$evt=[Threading.EventWaitHandle]::new($false,[Threading.EventResetMode]::ManualReset,$id)
try {
    $params='-X utf8 -u worker.py "'+$folder+'" steel '+$id
    $runtime=Join-Path $env:USERPROFILE '.codex\runtimes\portal-rim\Scripts\python.exe'
    $log=Join-Path $folder ('implicit-'+$token+'.log')
    $err=Join-Path $folder ('error-implicit-'+$token+'.log')
    $proc=Start-Process -FilePath $runtime -ArgumentList $params -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError $err -PassThru
    if (-not $evt.WaitOne(30000)) {throw "No acknowledgement. See $err"}
    $state=Get-Content -LiteralPath (Join-Path $folder 'progress.json') -Encoding UTF8 -Raw | ConvertFrom-Json
    $state | Select-Object phase,method,pid,t,frame,implicit_steps,dt,subcycles,residual_m,peak_contact_phase,energy_drift_J,energy_gain_J,reason
    if ($state.phase -ne 'running' -or $state.method -ne 'generalized-alpha-D4-v2' -or $state.implicit_steps -lt 1) {
        Get-Content -LiteralPath $err -Encoding UTF8 -Tail 10
        throw 'Implicit start failed'
    }
    Write-Output $log
} finally {
    $evt.Dispose()
}
