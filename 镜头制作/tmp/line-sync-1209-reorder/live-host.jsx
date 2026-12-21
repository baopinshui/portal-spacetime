(function(){
var msg=new BridgeTalk();msg.target="premierepro";
msg.body='(function(){try{return "OK "+$.evalFile(File("D:/传送门/tmp/line-sync-1209-reorder/proof.jsx"));}catch(e){return "ERROR "+e+" line "+e.line;}})()';
function record(m){var f=File("D:/传送门/tmp/line-sync-1209-reorder/live-result.txt");f.encoding="UTF8";f.open("w");f.write(m.body);f.close();}
msg.onResult=record;msg.onError=record;msg.send(50);
})()