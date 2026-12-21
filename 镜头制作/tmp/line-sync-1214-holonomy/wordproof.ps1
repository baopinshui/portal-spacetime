$ErrorActionPreference="Stop"
$inputFile=Join-Path $PSScriptRoot '讲稿.docx'
$pdf=Join-Path $PSScriptRoot 'proof.pdf'
$office=New-Object -ComObject Word.Application
if ($office.Documents.Count -gt 0){throw "Busy Word session"}
$office.Visible=$false
$office.DisplayAlerts=0
try {
 $office.AutomationSecurity=3
 $doc=$office.Documents.Open($inputFile,$false,$true,$false)
 try {
   $doc.ExportAsFixedFormat($pdf,17)
   $doc.ComputeStatistics(2)
 } finally { $doc.Close(0) }
} finally { $office.Quit(0) }


