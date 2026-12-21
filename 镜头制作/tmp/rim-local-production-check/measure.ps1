$ErrorActionPreference='Stop'
$benchDirectory=Split-Path -Parent $MyInvocation.MyCommand.Path
$counterLog=Join-Path $benchDirectory 'load-during-timing.tsv'
$benchLog=Join-Path $benchDirectory 'paired-timing.log'
$benchErrors=Join-Path $benchDirectory 'paired-timing-errors.log'
$script:benchmark=$null
Get-Counter '\GPU Engine(*)\Utilization Percentage' -SampleInterval 1 -Continuous | ForEach-Object {
  $sample=$_
  $rows=foreach ($s in $sample.CounterSamples) {
    if ($s.CookedValue -lt 1.5) { continue }
    $procNumber=[int]([regex]::Match($s.InstanceName,'pid_(\d+)').Groups[1].Value)
    $procName=(Get-Process -Id $procNumber -ErrorAction SilentlyContinue).ProcessName
    "{0:o} {1} {2} {3:F1} {4}" -f $sample.Timestamp,$procNumber,$procName,$s.CookedValue,$s.InstanceName
  }
  [IO.File]::AppendAllText($counterLog,("{0:o} sampled" -f $sample.Timestamp)+[Environment]::NewLine+($rows -join [Environment]::NewLine)+[Environment]::NewLine)
  if (!$script:benchmark) {
    $script:benchmark=Start-Process -FilePath (Get-Command node).Source -ArgumentList 'tmp/rim-local-production-check/bench.cjs' -WorkingDirectory $PWD -WindowStyle Hidden -RedirectStandardOutput $benchLog -RedirectStandardError $benchErrors -PassThru
  } elseif ($script:benchmark.HasExited) {
    Get-Content -LiteralPath $benchErrors
    Get-Content -LiteralPath $benchLog -Tail 5
    exit $script:benchmark.ExitCode
  }
}
