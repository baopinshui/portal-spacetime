(function(){app.enableQE();var s=app.project.activeSequence,q=qe.project.getActiveSequence(),T=Number(s.timebase),a=[];for(var i=0;i<s.videoTracks.numTracks;i++){var v=s.videoTracks[i];for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.start.ticks/T<4400&&c.end.ticks/T>4300)a.push([i,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.getSpeed(),c.projectItem.getMediaPath()]);}}function t(n){var x=new Time();x.ticks=String(n*T);return x;}for(var n=4333;n<=4343;n++){q.exportFramePNG(t(n).getFormatted(t(1),108),File("D:/传送门/tmp/desk-fixboost/checked"+n+".png").fsName);}return a.join("|");})();




