(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-title/';
if (p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('项目或序列不符');
var step=new Time();step.ticks=String(T);
app.enableQE();var q=qe.project.getActiveSequence();
for(var i=0,frames=[73138,124029];i<frames.length;i++){var t=new Time();t.ticks=String(frames[i]*T);q.exportFramePNG(t.getFormatted(step,108),File(dir+'ref-'+frames[i]+'.png').fsName);}
return 'two references';
})();
