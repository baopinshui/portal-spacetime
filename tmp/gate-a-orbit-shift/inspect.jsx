(function(){var p=app.project,s=p.activeSequence,T=Number(s.timebase),r=[];if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');for(var i=0;i<s.videoTracks.numTracks;i++){var a=s.videoTracks[i].clips;for(var j=0;j<a.numItems;j++){var c=a[j];if(c.start.ticks/T<53100&&c.end.ticks/T>49500)r.push([i,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T,c.projectItem.getMediaPath()].join('|'));}}return [s.getPlayerPosition().ticks/T,r.join('\n')].join('\n');})()


