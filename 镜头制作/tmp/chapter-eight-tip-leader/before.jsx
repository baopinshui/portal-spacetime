(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-tip-leader/';
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==T)throw Error('工程不符');
app.enableQE();
var q=qe.project.getActiveSequence(),step=new Time(),cursor=s.getPlayerPosition().ticks;
step.ticks=String(T);
var frames=[126121,126122,126169,126235,126247,126442,126504,126524,126525,126526,126527,126528,126529,126560,126590,126621,126664,126692,126729,126730,126731,126732,126733,126734,126745,126834,126851,126893,126894,126907,126920,126946,126947,127029,127331,127332];
for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File(dir+'before-'+frames[i]+'.png').fsName);
}
if(s.getPlayerPosition().ticks!==cursor)s.setPlayerPosition(cursor);
return 'exported '+frames.length+' PR frames, playhead '+Number(s.getPlayerPosition().ticks)/T;
})()
