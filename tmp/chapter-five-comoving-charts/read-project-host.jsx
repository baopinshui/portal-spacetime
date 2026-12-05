(function(){
  var msg=new BridgeTalk();msg.target='premierepro';
  var input=File("D:/传送门/tmp/chapter-five-comoving-charts/read-project.jsx");input.encoding='UTF-8';if(!input.open('r'))throw Error('脚本打开失败');
  var body=input.read();input.close();
  msg.body='(function(){try{return "OK "+eval('+body.toSource()+');}catch(e){return "ERROR "+e.toString()+" line "+e.line;}})()';
  function record(value){var f=File("D:/传送门/tmp/chapter-five-comoving-charts/read-project-result.txt");f.encoding='UTF-8';f.open('w');f.write(value);f.close();}
  msg.onResult=function(m){record(m.body);};msg.onError=function(m){record('ERROR '+m.body);};
  msg.send(75);
})();