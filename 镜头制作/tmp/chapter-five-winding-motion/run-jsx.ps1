param([Parameter(Mandatory=$true)][string]$ScriptName)
$sceneDir = $PSScriptRoot
$jsxPath = Join-Path $sceneDir ($ScriptName + '.jsx')
$resultPath = Join-Path $sceneDir ($ScriptName + '-result.txt')
if (Test-Path -LiteralPath $resultPath) { throw "已有执行回执 $resultPath" }
$encodedScriptPath = ConvertTo-Json ($jsxPath.Replace('\','/')) -Compress
$encodedResultPath = ConvertTo-Json ($resultPath.Replace('\','/')) -Compress
$runner = @"
(function(){
  var msg=new BridgeTalk();msg.target='premierepro';
  var input=File($encodedScriptPath);input.encoding='UTF-8';if(!input.open('r'))throw Error('脚本打开失败');
  var body=input.read();input.close();
  msg.body='(function(){try{return "OK "+eval('+body.toSource()+');}catch(e){return "ERROR "+e.toString()+" line "+e.line;}})()';
  function record(value){var f=File($encodedResultPath);f.encoding='UTF-8';f.open('w');f.write(value);f.close();}
  msg.onResult=function(m){record(m.body);};msg.onError=function(m){record('ERROR '+m.body);};
  msg.send(75);
})();
"@
$wrapperPath = Join-Path $sceneDir ($ScriptName + '-host.jsx')
[IO.File]::WriteAllText($wrapperPath,$runner,[Text.UTF8Encoding]::new($true))
$ae = 'D:/Adobe/Adobe After Effects 2022/Support Files/AfterFX.exe'
Start-Process -FilePath $ae -ArgumentList @('-r',('"' + $wrapperPath + '"')) -WindowStyle Hidden
for($i=0;$i -lt 160;$i++){
  if(Test-Path -LiteralPath $resultPath){$answer=Get-Content $resultPath -Raw -Encoding utf8; if($answer -notmatch '^OK'){ throw $answer }; $answer; return}
  Start-Sleep -Milliseconds 500
}
throw "Premiere 回执超时"
