(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-install-burst/';
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==T)throw Error('工程不符');
app.enableQE();
var q=qe.project.getActiveSequence(),step=new Time(),cursor=s.getPlayerPosition().ticks;
step.ticks=String(T);
var frames=[123602,123626,123627,123641,123645,123650,123660,123664,123676,123679,123682,123704,123755,123812,123918,123971,124028,124029];
for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File(dir+'live-'+frames[i]+'.png').fsName);
}
if(s.getPlayerPosition().ticks!==cursor)s.setPlayerPosition(cursor);
return 'exported '+frames.length+' PR frames, playhead '+Number(s.getPlayerPosition().ticks)/T;
})()
