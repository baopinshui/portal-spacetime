$ErrorActionPreference = 'Stop'
$taskRoot = (Resolve-Path -LiteralPath 'D:\传送门').Path.TrimEnd('\')
$assetRoot = Join-Path $taskRoot 'examples\elastic-results'
$names = @('rel_near','rel_far','soft_near','soft_far','hard_near','hard_far')
$targets = [System.Collections.Generic.List[string]]::new()
$sources = [System.Collections.Generic.List[string]]::new()
foreach ($name in $names) {
    $meta = Get-Content -LiteralPath (Join-Path $assetRoot ($name+'.metadata.json')) -Raw -Encoding UTF8 | ConvertFrom-Json
    $source = (Resolve-Path -LiteralPath (Join-Path $taskRoot $meta.source)).Path
    if (!$source.StartsWith($taskRoot+'\offline-solid\',[StringComparison]::OrdinalIgnoreCase)) { throw "Unexpected source: $source" }
    $parent = Split-Path -Parent $source
    if ($parent -notmatch '\\(production_axis15_(near|far)_n48|soft_(near|far)_n48_fine_dt|hard_(near|far)_p16_dt240)$') { throw "Unexpected target: $parent" }
    $targets.Add($parent); $sources.Add($source)
    foreach ($suffix in @('.metadata.json','.scene.json','.psolid.gz','.lod.gz','.bvh.gz')) {
        $targets.Add((Resolve-Path -LiteralPath (Join-Path $assetRoot ($name+$suffix))).Path)
    }
}
# Resolve and check every exact deletion target before any removal. No shell handoff.
foreach ($target in $targets) {
    $resolved = (Resolve-Path -LiteralPath $target).Path
    if (!$resolved.StartsWith($taskRoot+'\',[StringComparison]::OrdinalIgnoreCase) -or $resolved -match 'center') { throw "Unsafe target: $resolved" }
    $item = Get-Item -LiteralPath $resolved
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Reparse target: $resolved" }
}
$preserved = @()
foreach ($name in @('rel_center','soft_center','hard_center')) {
    $meta = Get-Content -LiteralPath (Join-Path $assetRoot ($name+'.metadata.json')) -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($path in @((Join-Path $taskRoot $meta.source),(Join-Path $assetRoot ($name+'.psolid.gz')))) {
        $item = Get-Item -LiteralPath $path
        $preserved += [pscustomobject]@{ path=$item.FullName; bytes=$item.Length }
    }
}
$entries = @($targets | ForEach-Object {
    $item = Get-Item -LiteralPath $_
    $bytes = if ($item.PSIsContainer) { (Get-ChildItem -LiteralPath $_ -Recurse -File | Measure-Object Length -Sum).Sum } else { $item.Length }
    [pscustomobject]@{path=$_;bytes=[long]$bytes}
})
$total = [long](($entries | Measure-Object bytes -Sum).Sum)
$manifest = [ordered]@{ status='prepared'; requested='Remove only six off-center high-resolution result sets and their render assets'; targets=$entries; preserved=$preserved; bytes=$total; timestamp=(Get-Date).ToString('o') }
$logPath = Join-Path $taskRoot 'offline-solid\deleted-offset-highres.json'
$manifest | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $logPath -Encoding UTF8
foreach ($target in $targets) { Remove-Item -LiteralPath $target -Recurse -Force }
foreach ($kind in @('rel','soft','hard')) {
    $path = Join-Path $assetRoot ($kind+'.scenes.json')
    $doc = Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json
    $doc.scenes = @($doc.scenes | Where-Object { $_.asset -eq ($kind+'_center.psolid.gz') })
    if ($doc.scenes.Count -ne 1) { throw "Unexpected center scene count: $path" }
    $doc | ConvertTo-Json -Depth 100 | Set-Content -LiteralPath $path -Encoding UTF8
}
foreach ($entry in $preserved) {
    if ((Get-Item -LiteralPath $entry.path).Length -ne $entry.bytes) { throw "Preserved file changed: $($entry.path)" }
}
foreach ($target in $targets) { if (Test-Path -LiteralPath $target) { throw "Target still present: $target" } }
$manifest.status='complete'
$manifest | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $logPath -Encoding UTF8
Write-Output ("Deleted {0} exact targets, freed {1:N3} GiB ({2} bytes). Three center sources and render datasets verified unchanged in size." -f $targets.Count,($total/1GB),$total)
