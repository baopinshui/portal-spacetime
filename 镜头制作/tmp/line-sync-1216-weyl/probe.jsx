(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||+s.timebase!==T)throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks,r=[pos/T,s.end/T,s.getInPoint(),s.getOutPoint(),s.sequenceID];
 for(var v=0;v<s.videoTracks.numTracks;v++){var tr=s.videoTracks[v],cl=tr.clips;r.push('V'+(v+1)+' '+cl.numItems);
 for(var i=0;i<cl.numItems;i++){var c=cl[i];if(c.end.ticks/T>122115)r.push([v+1,c.name,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T]);}}
 return r.join('\n');})()