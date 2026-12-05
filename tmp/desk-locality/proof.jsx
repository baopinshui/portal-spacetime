(function(){
 var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence(),r=[];
 function time(n){var v=new Time();v.ticks=String(Math.round(n*T));return v;}
 for(var i=0;i<s.videoTracks[0].clips.numItems;i++){var c=s.videoTracks[0].clips[i];if(c.start.ticks/T==10019||c.start.ticks/T==9198)r.push([c.start.ticks/T,c.end.ticks/T,c.projectItem.getMediaPath()]);}
 var frames=[10018,10019,10250,10570,10830,10981];for(var j=0;j<frames.length;j++){var n=frames[j];q.exportFramePNG(time(n).getFormatted(time(1),108),File("D:/传送门/tmp/desk-locality/pr"+n+".png").fsName);}
 return r.join("|");
})();










