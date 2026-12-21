(function(){
 var p=app.project,s=p.activeSequence,tick=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.end)!==148609*tick)throw Error('timeline changed');
 var pos=s.getPlayerPosition().ticks;
 app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(tick);
 try{
   var test=[127788,128580,132163];
   for(var i=0;i<test.length;i++){
     var m=new Time();m.ticks=String(test[i]*tick);
     q.exportFramePNG(m.getFormatted(step,108),File('D:/传送门/tmp/line-sync-1214-gravity/pr-'+test[i]+'.png').fsName);
   }
 } finally {s.setPlayerPosition(pos);}
 return [s.getPlayerPosition().ticks,s.videoTracks[0].clips.numItems,s.videoTracks[1].clips.numItems].join('|');
})()
