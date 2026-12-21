(function(){
var m=new BridgeTalk();m.target="premierepro";
m.body='(function(){try{return "OK "+$.evalFile(File("D:/传送门/tmp/chapter-eight-shrinking-gate/inspect.jsx"));}catch(e){return "ERROR "+e+" line "+e.line;}})()';
function save(r){var f=File("D:/传送门/tmp/chapter-eight-shrinking-gate/inspect-reply.txt");f.encoding="UTF8"; f.open("w");f.write(r.body);f.close();}
m.onError=save;m.onResult=save;m.send(210);
})();