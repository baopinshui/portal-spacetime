(function(){
 var p=app.project,s=p.activeSequence,t=4233600000,tracks=[],audio=[],end=0;
 if(!s || s.name!=='传送门' || s.timebase!=t)throw Error('序列不匹配');
 for(var j=0;j<s.videoTracks.numTracks;j++){var tr=s.videoTracks[j],last=null;if(!tr.isMuted())for(var k=0;k<tr.clips.numItems;k++){var c=tr.clips[k];if(!c.disabled){last=c;end=Math.max(end,Number(c.end.ticks)/t);}}
 tracks.push(last?[j,tr.clips.numItems,last.name,last.end.ticks/t]:[j,0]);}
 for(j=0;j<s.audioTracks.numTracks;j++){tr=s.audioTracks[j];audio.push([j,tr.clips.numItems,tr.isMuted()]);}
 return JSON.stringify({project:p.path,seq:s.name,tracks:tracks,audio:audio,last:end,inpoint:s.getInPoint(),outpoint:s.getOutPoint(),seqend:s.end,position:s.getPlayerPosition().ticks,width:s.frameSizeHorizontal,height:s.frameSizeVertical});
})()
