(function(){
 var base='D:/传送门/tmp/time-machine-smooth-overhead/';
 var cmd=new File(base+'run-target.txt');cmd.encoding='UTF-8';cmd.open('r');var target=cmd.read().replace(/^\uFEFF|\s+$/g,'');cmd.close();
 var msg=new BridgeTalk();msg.target='premierepro';msg.body="$.evalFile("+File(base+target).fsName.toSource()+")";
 function log(t){var f=new File(base+'adobe-result.txt');f.encoding='UTF-8';f.open('w');f.write(String(t));f.close();}
 msg.onResult=function(r){log(r.body)};msg.onError=function(r){log('ERROR '+r.body)};
 if(!msg.send(40))log('BridgeTalk timeout '+BridgeTalk.getTargets());
})();
