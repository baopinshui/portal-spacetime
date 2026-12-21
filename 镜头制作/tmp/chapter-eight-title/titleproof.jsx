(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-title/';
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('工程不符');
app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
var frames=[123654,123657,123658,123705,123778];
for(var i=0;i<frames.length;i++){var t=new Time();t.ticks=String(frames[i]*T);q.exportFramePNG(t.getFormatted(step,108),File(dir+'title-'+frames[i]+'.png').fsName);}
return 'exported five title frames';
})()
