(function(){var p=app.project,s=p.activeSequence,T=4233600000,d="D:/传送门/tmp/chapter-eight-cone/";
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('wrong sequence');
app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
var fr=[124271,124272,124304,124398,124444,124553,124596,124614,124615,124709,124760,124825,124882,124905,124906,124925,124960,124994,125032,125065,125102,125144,125170,125171,125219];for(var k=0;k<fr.length;k++){var t=new Time();t.ticks=String(fr[k]*T);q.exportFramePNG(t.getFormatted(step,108),File(d+'final-'+fr[k]+'.png').fsName);}
return [s.end/T,s.getPlayerPosition().ticks/T,fr.length];})();