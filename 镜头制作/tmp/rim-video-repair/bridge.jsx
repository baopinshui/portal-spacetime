(function(){
 var base='D:/传送门/tmp/rim-video-repair/';
 var cmd=File(base+'target.txt');cmd.encoding='UTF-8';cmd.open('r');var target=cmd.read().replace(/^\uFEFF|\s+$/g,'');cmd.close();
 var msg=new BridgeTalk();msg.target='premierepro';msg.body="$.evalFile("+File(base+target+'.jsx').fsName.toSource()+")";
 function log(t){var f=File(base+target+'-result.txt');f.encoding='UTF-8';f.open('w');f.write(String(t));f.close();}
 msg.onResult=function(r){log(r.body)};msg.onError=function(r){log('ERROR '+r.body)};
 if(!msg.send(80))log('BridgeTalk timeout');
})()
