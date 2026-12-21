param([Parameter(Mandatory=$true)][string]$Folder,[switch]$Monitor)
$ErrorActionPreference='Stop'
$runtime=Join-Path $env:USERPROFILE '.codex\runtimes\portal-rim\Scripts'
$token=[guid]::NewGuid().ToString('N')
if (-not $Monitor) {
    New-Item -ItemType Directory -Path $Folder -Force | Out-Null
    if(Test-Path -LiteralPath (Join-Path $Folder 'summary.json')) {throw 'Job already ended'}
    $id='Local\WeylPlane_'+$token
    $evt=[Threading.EventWaitHandle]::new($false,[Threading.EventResetMode]::ManualReset,$id)
    try {
        $err=Join-Path $Folder ('error-'+$token+'.log')
        $params='-X utf8 -u planar_worker.py "'+$Folder+'" '+$id
        $proc=Start-Process -FilePath (Join-Path $runtime 'python.exe') -ArgumentList $params -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $Folder ('worker-'+$token+'.log')) -RedirectStandardError $err -PassThru
        if(-not $evt.WaitOne(60000)){throw "No worker acknowledgement. $err"}
        $d=Get-Content -LiteralPath (Join-Path $Folder 'progress.json') -Encoding UTF8 -Raw | ConvertFrom-Json
        if($d.phase -ne 'running' -or $d.steps -lt 1){
            Get-Content -LiteralPath $err -Encoding UTF8 -Tail 12
            throw 'Planar solver did not start'
        }
        $d | Select-Object phase,pid,n,t,steps,dt,frame,rear_s,target_s | Format-List
        [IO.File]::WriteAllText((Join-Path $PSScriptRoot 'planar-latest.txt'),$Folder)
    } finally {$evt.Dispose()}
}
$id='Local\WeylPlaneWindow_'+$token
$evt=[Threading.EventWaitHandle]::new($false,[Threading.EventResetMode]::ManualReset,$id)
try {
    $params='-X utf8 planar_monitor.py "'+$Folder+'" '+$id
    $win=Start-Process -FilePath (Join-Path $runtime 'pythonw.exe') -ArgumentList $params -WorkingDirectory $PSScriptRoot -WindowStyle Normal -PassThru
    if(-not $evt.WaitOne(20000)){throw 'Monitor unavailable; see window-error.txt'}
    Write-Output ('Monitor visible, PID '+$win.Id)
    Write-Output $Folder
} finally {$evt.Dispose()}
