$ErrorActionPreference='Stop'
$d=(Resolve-Path 'tmp/pr-word-1128').Path
$w=New-Object -ComObject Word.Application
$w.Visible=$false
$w.DisplayAlerts=0
try {
 foreach($pair in @(@('讲稿.docx','full'),@('讲稿_一行一屏.docx','lines'))){
 $doc=$w.Documents.Open((Resolve-Path $pair[0]).Path,$false,$true,$false)
 Write-Host "render" $doc.Name $doc.ComputeStatistics(2)
 $doc.ExportAsFixedFormat([IO.Path]::Combine($d,$pair[1]+'.pdf'),17,$false,0,0,1,1,0,$true,$true,0,$true,$true,$false)
 $doc.Close(0)
 }
}finally{$w.Quit(0)}
