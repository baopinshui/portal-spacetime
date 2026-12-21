(function(){var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-title/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
var ks=[0,500,740,1060,1285];
for(var i=0;i<ks.length;i++){var t=new Time();t.ticks=String((122743+ks[i])*T);q.exportFramePNG(t.getFormatted(step,108),File(dir+'live-'+ks[i]+'.png').fsName);}
return 'sampled 5 frames';})()
