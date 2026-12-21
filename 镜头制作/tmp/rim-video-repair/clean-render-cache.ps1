param([switch]$Apply)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath 'D:\传送门\tmp\rim-video-repair').ProviderPath
if ($root -ne $PSScriptRoot) { throw 'Unexpected script location' }
$cacheDirs = @(Get-ChildItem -LiteralPath $root -Directory -Force | Where-Object {
    $_.Name -in 'frames','pack' -or $_.Name -cmatch '^profile-[1-7](?:-[a-zA-Z0-9]{6})?$'
})
$files = [Collections.Generic.List[IO.FileInfo]]::new()
$dirs = [Collections.Generic.List[IO.DirectoryInfo]]::new()
foreach ($cache in $cacheDirs) {
    if ($cache.Parent.FullName -ne $root) { throw $cache.FullName }
    $pending = [Collections.Generic.Stack[IO.DirectoryInfo]]::new()
    $pending.Push($cache)
    while ($pending.Count) {
        $dir = $pending.Pop()
        if ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected link: $dir" }
        $dirs.Add($dir)
        foreach ($item in $dir.EnumerateFileSystemInfos()) {
            if (-not $item.FullName.StartsWith($cache.FullName + '\', [StringComparison]::OrdinalIgnoreCase) -or
                ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw $item.FullName }
            if ($item -is [IO.DirectoryInfo]) { $pending.Push($item) } else { $files.Add($item) }
        }
    }
}
Write-Output "Selected $($cacheDirs.Count) cache roots containing $($files.Count) file entries."
if (!$Apply) { return }
$freeBefore = [IO.DriveInfo]::new('D').AvailableFreeSpace
foreach ($file in $files) { $file.Delete() }
for ($i = $dirs.Count - 1; $i -ge 0; $i--) { $dirs[$i].Delete($false) }
foreach ($cache in $cacheDirs) {
    if (Test-Path -LiteralPath $cache.FullName) { throw "Still present: $cache" }
}
$freeAfter = [IO.DriveInfo]::new('D').AvailableFreeSpace
Write-Output "Free bytes: $freeBefore -> $freeAfter. All selected cache roots removed."
