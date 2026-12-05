(function(){var p=app.project,s=p.activeSequence,T=Number(s.timebase),r=[];for(var t=0;t<s.videoTracks.numTracks;t++){var tr=s.videoTracks[t];for(var i=0;i<tr.clips.numItems;i++){var c=tr.clips[i];if(c.start.ticks/T<18000&&c.end.ticks/T>17370)r.push([t,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T,c.getSpeed(),c.projectItem.getMediaPath()].join("|"));}}return [p.path,s.name,T,s.getPlayerPosition().ticks/T,r.join("\n")].join(" / ");})();



