(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||+s.timebase!==T)throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks,r=[pos/T,s.end/T];
 function frame(t){return Math.round(t.ticks/T)}
 for(var v=0;v<s.videoTracks.numTracks;v++){var tr=s.videoTracks[v],cl=tr.clips;
 for(var i=0;i<cl.numItems;i++){var c=cl[i];if(frame(c.end)>133716&&frame(c.start)<999999)r.push([v,c.name,frame(c.start),frame(c.end),frame(c.inPoint),frame(c.outPoint),c.projectItem.getMediaPath()]);}}
 return r.join(' / ');})()









