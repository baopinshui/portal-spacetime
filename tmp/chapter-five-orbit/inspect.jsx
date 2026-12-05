(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,pr=File('D:/传送门/剪辑/传送门.prproj');
 if(!s||p.path!==pr.fsName||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('活动工程不符');
 var list=[];
 for(var k=0;k<s.videoTracks.numTracks;k++)for(var j=0;j<s.videoTracks[k].clips.numItems;j++){
  var c=s.videoTracks[k].clips[j];if(c.start.ticks/T<60500&&c.end.ticks/T>59900)list.push([k,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T,c.projectItem.getMediaPath()].join(' | '));
 }return list.join('\n')+'\nPlayhead '+s.getPlayerPosition().ticks/T;
})();
