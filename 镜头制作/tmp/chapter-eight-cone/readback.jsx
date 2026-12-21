(function(){var p=app.project,s=p.activeSequence,T=4233600000,d="D:/传送门/tmp/chapter-eight-cone/";
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('wrong sequence');
var f=File(d+'readback.txt');if(!f.open('r'))throw Error('missing range');var begin=parseInt(f.read(),10);f.close();
var end=Math.min(125231,begin+96);
app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
for(var k=begin;k<end;k++){var dest=File(d+'readback/'+k+'.png');if(!dest.exists){var t=new Time();t.ticks=String(k*T);q.exportFramePNG(t.getFormatted(step,108),dest.fsName);}}
return [begin,end,s.getPlayerPosition().ticks/T];})();