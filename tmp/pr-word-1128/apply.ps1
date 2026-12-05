$ErrorActionPreference='Stop'
$base=(Get-Location).Path
$dir=Join-Path $base 'tmp/pr-word-1128'
$edits=Get-Content (Join-Path $dir 'replacement.json') -Encoding UTF8 -Raw | ConvertFrom-Json
$word=[Runtime.InteropServices.Marshal]::GetActiveObject('Word.Application')
$lines=$word.Documents.Item('讲稿_一行一屏.docx')
if (!$lines.Saved -or $lines.FullName -ne (Join-Path $base '讲稿_一行一屏.docx')) {throw '逐行稿当前版本有变化'}
$full=$word.Documents.Open((Join-Path $base '讲稿.docx'),$false,$false,$false)
try {
 if ($lines.ReadOnly -or $full.ReadOnly -or $lines.TrackRevisions -or $full.TrackRevisions) {throw '文档处于只读或修订状态'}
 $a=$lines.Range($lines.Paragraphs.Item(87).Range.Start,($lines.Paragraphs.Item(97).Range.End-1))
 if($a.Text -cne ($edits.old -join [char]13)) {throw '逐行稿原文不匹配'}
 $p=$full.Paragraphs.Item(9).Range
 $old=$edits.old -join ''
 $pos=$p.Text.IndexOf($old,[StringComparison]::Ordinal)
 if($pos -lt 0){throw '整段稿原文不匹配'}
 $b=$full.Range(($p.Start+$pos),($p.Start+$pos+$old.Length))
 if($b.Text -cne $old){throw '整段稿位置不匹配'}
 $b.Text=$edits.new -join ''
 $a.Text=$edits.new -join [char]13
 $lines.Save()
 $full.Save()
 $lines.ExportAsFixedFormat((Join-Path $dir 'lines.pdf'),17)
 $full.ExportAsFixedFormat((Join-Path $dir 'full.pdf'),17)
} finally {
 $full.Close(0)
}
