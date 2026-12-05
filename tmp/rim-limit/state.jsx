(function(){var p=app.project,s=p.activeSequence,T=Number(s.timebase),r=[];for(var v=0;v<s.videoTracks.numTracks;v++){var tr=s.videoTracks[v];for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];if(c.start.ticks/T<32500&&c.end.ticks/T>30880)r.push([v,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T,c.projectItem.getMediaPath()]);}} return p.path+"\n"+r.join("\n");})()


