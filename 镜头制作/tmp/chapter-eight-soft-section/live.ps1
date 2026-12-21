param([Parameter(Mandatory=$true)][ValidatePattern('^[a-z]+$')][string]$Operation)
$ErrorActionPreference='Stop'
$file=(Join-Path $PSScriptRoot ($Operation+'.jsx')).Replace('\','/')
$answer=(Join-Path $PSScriptRoot ($Operation+'-reply.txt')).Replace('\','/')
$wrapper=@"
(function(){
var m=new BridgeTalk();m.target="premierepro";
m.body='(function(){try{return "OK "+$.evalFile(File("$file"));}catch(e){return "ERROR "+e+" line "+e.line;}})()';
function save(r){var f=File("$answer");f.encoding="UTF8"; f.open("w");f.write(r.body);f.close();}
m.onError=save;m.onResult=save;m.send(210);
})();
"@
$runner=Join-Path $PSScriptRoot ($Operation+'-host.jsx')
[IO.File]::WriteAllText($runner,$wrapper,[Text.UTF8Encoding]::new($true))
$psApp=New-Object -ComObject Photoshop.Application
$null=$psApp.DoJavaScriptFile($runner)
$result=Get-Content -Encoding utf8 -LiteralPath $answer -Raw
if (!$result.StartsWith('OK ')) {throw $result}
$result
