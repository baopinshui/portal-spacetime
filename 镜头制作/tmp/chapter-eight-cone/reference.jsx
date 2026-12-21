(function(){var p=app.project,s=p.activeSequence,T=4233600000,d="D:/传送门/tmp/chapter-eight-cone/";
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('wrong sequence');
app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
var fr=[3925,8780,9220,9350,12075,13310,13953,33771,66278,83993,122234,125242];for(var k=0;k<fr.length;k++){var t=new Time();t.ticks=String(fr[k]*T);q.exportFramePNG(t.getFormatted(step,108),File(d+'reference-'+fr[k]+'.png').fsName);}
return [s.end/T,s.getPlayerPosition().ticks/T,fr.length];})();