(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-fix-foreground/';
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==T)throw Error('工程不符');
app.enableQE();
var q=qe.project.getActiveSequence(),step=new Time(),cursor=s.getPlayerPosition().ticks;
step.ticks=String(T);
var frames=[124029,124190,124271,124272,124273,124274,124275,124276,124277,124280,124285,124292,124299,124307,124314,124319,124320,124321];
for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File(dir+'before-'+frames[i]+'.png').fsName);
}
if(s.getPlayerPosition().ticks!==cursor)s.setPlayerPosition(cursor);
return 'exported '+frames.length+' PR frames, playhead '+Number(s.getPlayerPosition().ticks)/T;
})()
