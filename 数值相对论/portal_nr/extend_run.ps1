# Run in a separate pwsh process, with its stdout and stderr redirected to
# logs\<Run>\run.log and error.log. Do not signal or modify the live solver.
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^full_[0-9]+$')][string]$From,
    [Parameter(Mandatory=$true)][ValidatePattern('^full_[0-9]+$')][string]$Run,
    [Parameter(Mandatory=$true)][double]$Target
)
$ErrorActionPreference='Stop'
$logs=Join-Path $PSScriptRoot "logs\$Run"
$old=Get-Content -LiteralPath (Join-Path $PSScriptRoot "logs\$From\launch.json") -Raw -Encoding utf8 |
    ConvertFrom-Json -DateKind String
$output=Join-Path (Split-Path -LiteralPath $old.archive) $Run
if ($old.version -ne 'v6' -or $Target -le $old.target_t -or ![double]::IsFinite($Target)) {throw 'Expected a later v6 coordinate time'}
if ((Test-Path -LiteralPath $output) -or (Test-Path -LiteralPath (Join-Path $logs 'launch.json'))) {throw 'Output already exists'}
$origin=$old.origin_time ?? $old.launch_time
$deadline=[DateTimeOffset]::Parse($origin).AddSeconds($old.total_wall_s)
$invariant=[Globalization.CultureInfo]::InvariantCulture
$solver=Join-Path $logs 'source\production.py'
if (!(Test-Path -LiteralPath $solver -PathType Leaf)) {throw 'Missing solver snapshot'}
$plan=[ordered]@{
    launch_time=(Get-Date -Format o); origin_time=$origin; launcher_pid=$PID
    cwd=$old.cwd; python=$old.python; stdout=(Join-Path $logs 'run.log'); stderr=(Join-Path $logs 'error.log')
    predecessor=$From; previous_archive=$old.archive; previous_stdout=$old.stdout
    archive=$output; version='v6'; radius_m=$old.radius_m; a_m=$old.a_m; h_m=$old.h_m; c=1
    target_t=$Target; target_tau=($Target/$old.h_m); total_wall_s=$old.total_wall_s
    reserve_bytes=$old.reserve_bytes; deadline=$deadline.ToString('o')
}
$plan | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $logs 'launch.json') -Encoding utf8
Write-Output "Waiting for $From to seal t=$($old.target_t), then continuing to t=$Target."
$previous=Get-Process -Id $old.launcher_pid -ErrorAction SilentlyContinue
if($previous){$previous.WaitForExit()}
$end=Get-Content -LiteralPath $old.stdout -Encoding utf8 -Tail 1 | ConvertFrom-Json
if ($end.stop -ne 'target time' -or [math]::Abs($end.tau*$old.h_m-$old.target_t) -gt 1e-12) {
    throw "Previous run did not reach the expected time. See $($old.stdout)"
}
$checkpoint=Join-Path $old.archive ('checkpoint_{0:D12}.npz' -f [long]$end.last)
$segment=Get-ChildItem -LiteralPath $old.archive -Directory -Filter 'segment_*' | Sort-Object Name -Descending | Select-Object -First 1
$row=Get-Content -LiteralPath (Join-Path $segment.FullName 'steps.jsonl') -Tail 1 -Encoding utf8 | ConvertFrom-Json
if (!(Test-Path -LiteralPath $checkpoint -PathType Leaf) -or $row.step -ne $end.last -or
    $row.tau -ne $end.tau -or $row.diagnostics.subcycle_midpoint -ne $false) {throw 'Missing synchronized final checkpoint'}
$left=[math]::Floor(($deadline-[DateTimeOffset]::Now).TotalSeconds)
if($left -le 0){throw 'Original wall budget exhausted'}
$parameters=@('-u','-X','utf8',$solver,'--output',$output,'--resume',$checkpoint,
    '--v6','--stop-t',$Target.ToString('R',$invariant),'--no-raw','--warn-surface',
    '--wall-seconds',$left.ToString($invariant),'--reserve-gb',($old.reserve_bytes/1e9).ToString('R',$invariant),
    '--check-every','8','--stride','3','--checkpoint-every','32','--window','8','--tol','1e-8','--workers','4')
$plan.resume=$checkpoint
$plan.initial_step=$end.last
$plan.initial_t=$end.t
$plan.previous_bytes=$end.archive_bytes
$plan.remaining_wall_s=$left
$plan.arguments=$parameters
$plan.solver_start=(Get-Date -Format o)
$plan | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $logs 'resume.json') -Encoding utf8
Write-Output "Resuming step $($end.last) at t=$($end.t) with $left seconds remaining."
Set-Location -LiteralPath $old.cwd
& $old.python @parameters
exit $LASTEXITCODE
