(function(){
var f=File('C:/Users/bcy00/AppData/Local/Temp/portal-title-hold-20261203/live.txt');f.encoding='UTF-8';f.open('w');
try {
 var p=app.project,s=p.activeSequence;
 f.writeln(p.path+'|'+s.name+'|'+s.getPlayerPosition().ticks+'|'+app.version);
 for(var j=0;j<2;j++){var cc=s.videoTracks[j].clips;for(var i=0;i<cc.numItems;i++){var c=cc[i];if(Number(c.start.ticks)/4233600000<3700) f.writeln(j+'|'+(Number(c.start.ticks)/4233600000)+'|'+(Number(c.end.ticks)/4233600000)+'|'+c.name);}}
}catch(e){f.writeln(String(e));}f.close();
})();
