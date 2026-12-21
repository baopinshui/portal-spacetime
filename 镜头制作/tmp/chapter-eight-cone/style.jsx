(function(){var p=app.project,s=p.activeSequence,T=4233600000,d="D:/传送门/tmp/chapter-eight-cone/";
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('wrong sequence');
app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
var fr=[82738,82816,83188,88090,120715,120874,121189,121316,125242,125532,126053,126322,127191,127534,128054];for(var k=0;k<fr.length;k++){var t=new Time();t.ticks=String(fr[k]*T);q.exportFramePNG(t.getFormatted(step,108),File(d+'style-'+fr[k]+'.png').fsName);}
return [s.end/T,s.getPlayerPosition().ticks/T,fr.length];})();