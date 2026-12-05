param([string[]]$jobs)
$ErrorActionPreference='Stop'
$env:ORBIT_FF=python -c "import imageio_ffmpeg as ff;print(ff.get_ffmpeg_exe())"
$env:TEMP=(Resolve-Path 'tmp/seam-audit').Path
$env:TMP=$env:TEMP
foreach($job in $jobs){
 node "tmp/seam-audit/$job/render.cjs"
 if ($LASTEXITCODE -ne 0){throw "render failed $job"}
 Write-Output "Finished $job"
}
