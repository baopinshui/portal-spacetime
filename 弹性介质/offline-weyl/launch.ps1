param([Parameter(Mandatory=$true)][string]$Results,[switch]$Monitor)
$ErrorActionPreference = 'Stop'
$runtime=Join-Path $env:USERPROFILE '.codex\runtimes\portal-rim\Scripts'
$events=@{}
$token=[Guid]::NewGuid().ToString('N')
$jobs=@('soft','gel','steel')
if(-not $Monitor) {
    New-Item -Path $Results -ItemType Directory -Force | Out-Null
    foreach($name in $jobs) {
        $folder=Join-Path $Results $name
        New-Item -Path $folder -ItemType Directory -Force | Out-Null
        $id='Local\Weyl_'+$token+'_'+$name
        $events[$name]=[Threading.EventWaitHandle]::new($false,[Threading.EventResetMode]::ManualReset,$id)
        $params='-X utf8 -u worker.py "'+$folder+'" '+$name+' '+$id
        $proc=Start-Process -FilePath (Join-Path $runtime 'python.exe') -ArgumentList $params -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $folder ('run-'+$token+'.log')) -RedirectStandardError (Join-Path $folder ('error-'+$token+'.log')) -PassThru
        Write-Output ($name+' process '+$proc.Id)
    }
    [IO.File]::WriteAllText((Join-Path $PSScriptRoot 'latest.txt'),$Results)
}
$id='Local\Weyl_'+$token+'_window'
$events['window']=[Threading.EventWaitHandle]::new($false,[Threading.EventResetMode]::ManualReset,$id)
$win=Start-Process -FilePath (Join-Path $runtime 'pythonw.exe') -ArgumentList ('-X utf8 window.py "'+$Results+'" '+$id) -WorkingDirectory $PSScriptRoot -WindowStyle Normal -PassThru
$ok=$true
foreach($key in $events.Keys) {
    if(-not $events[$key].WaitOne(30000)) {
        Write-Output ($key+' startup not acknowledged')
        $ok=$false
    } elseif($key -eq 'window') {
        Write-Output ('progress window visible '+$win.Id)
    } else {
        $d=Get-Content -LiteralPath (Join-Path $Results ($key+'\progress.json')) -Raw -Encoding UTF8 | ConvertFrom-Json
        Write-Output ($key+' '+$d.phase+' PID '+$d.pid+' steps '+$d.steps+' '+$d.reason)
        if($d.phase -eq 'error'){$ok=$false}
    }
    $events[$key].Dispose()
}
Write-Output $Results
if(-not $ok){throw 'Startup failed, see per-job logs.'}
