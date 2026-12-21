(function(){var s=app.project.activeSequence,T=4233600000,r=[];for(var v=0;v<s.videoTracks.numTracks;v++){var cs=s.videoTracks[v].clips;for(var j=0;j<cs.numItems;j++){var c=cs[j];if(c.end.ticks/T>=110600&&c.start.ticks/T<111900)r.push([v,c.start.ticks/T,c.end.ticks/T,c.name,c.inPoint.ticks/T,c.outPoint.ticks/T,c.getSpeed(),c.projectItem.getMediaPath()]);}}return s.name+' '+s.getPlayerPosition().ticks/T+' '+r.join('|');})()


