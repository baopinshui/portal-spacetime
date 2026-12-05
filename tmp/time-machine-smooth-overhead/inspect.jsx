(function(){
 var out=File('D:/传送门/tmp/time-machine-smooth-overhead/live.txt');out.encoding='UTF-8';out.open('w');
 try{
 var s=app.project.activeSequence,t=Number(s.getPlayerPosition().ticks),T=Number(s.timebase);
 out.writeln(app.project.path+' | '+s.name+' | '+t/T);
 for(var i=0;i<s.videoTracks[0].clips.numItems;i++){var c=s.videoTracks[0].clips[i];if((Number(c.start.ticks)<=t&&t<Number(c.end.ticks))||c.projectItem.getMediaPath().indexOf('右后方归位')>=0||c.projectItem.getMediaPath().indexOf('沿右上方')>=0)out.writeln([c.projectItem.getMediaPath(),Number(c.start.ticks)/T,Number(c.end.ticks)/T].join(' | '));}
 }catch(e){out.writeln(e)}out.close();
})()
