(function(){
var p=app.project,s=p.activeSequence;
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==4233600000)throw Error('project mismatch');
return [p.path,s.name,s.getPlayerPosition().ticks,s.end,s.videoTracks.numTracks,s.videoTracks[0].clips.numItems,s.videoTracks[0].clips[s.videoTracks[0].clips.numItems-1].end.ticks,s.getInPoint(),s.getOutPoint()].join('|');
})()
