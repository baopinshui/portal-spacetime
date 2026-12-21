(function(){var s=app.project.activeSequence,T=4233600000,rows=[];for(var v=0;v<s.videoTracks.numTracks;v++){var t=s.videoTracks[v];for(var i=0;i<t.clips.numItems;i++){var c=t.clips[i];if(c.start.ticks/T<91500 && c.end.ticks/T>90000)rows.push([v,c.start.ticks/T,c.end.ticks/T,c.name].join('|'));}}return [s.name,s.getPlayerPosition().ticks/T,rows.join(' / ')].join(' ');})();


