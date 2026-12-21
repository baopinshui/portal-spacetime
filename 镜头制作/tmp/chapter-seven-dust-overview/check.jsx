(function(){var s=app.project.activeSequence,T=4233600000,r=[];for(var v=0;v<s.videoTracks.numTracks;v++){var cs=s.videoTracks[v].clips;for(var j=0;j<cs.numItems;j++){var c=cs[j];if(c.end.ticks/T>=111660&&c.start.ticks/T<112400)r.push([v,c.start.ticks/T,c.end.ticks/T,c.name]);}}return s.name+' '+s.getPlayerPosition().ticks/T+' '+r.join('|');})()


