(function(){
var p=app.project,s=p.activeSequence,T=4233600000,d='D:/传送门/tmp/chapter-eight-mc-level-three/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('wrong project');
var pos=s.getPlayerPosition().ticks,r=[pos/T,s.end/T,s.getInPoint(),s.getOutPoint(),s.sequenceID]; 
for(var mode=0;mode<2;mode++){var tracks=mode?s.audioTracks:s.videoTracks;
for(var v=0;v<tracks.numTracks;v++){var tr=tracks[v],cl=tr.clips;
for(var i=0;i<cl.numItems;i++){var c=cl[i];if(c.end.ticks/T>122100&&c.start.ticks/T<125600)r.push([(mode?'A':'V')+(v+1),c.name,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T,c.disabled,c.projectItem.getMediaPath(),c.isSelected()]);}}}
var q=p.save(); if(q!==0&&q!==true)throw Error('save failed');var bk=File(d+'before.prproj');if(bk.exists||!File(p.path).copy(bk.fsName))throw Error('Cannot backup');
return r.join('\n');})()