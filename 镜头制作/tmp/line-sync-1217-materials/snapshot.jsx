(function(){
 var p=app.project,s=p.activeSequence,F=File('D:/传送门/剪辑/传送门.prproj'),T=4233600000;
 if(p.path!==F.fsName||!s||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('project changed');
 var r=[Number(s.end)/T,s.getPlayerPosition().ticks/T,s.getInPoint(),s.getOutPoint()];
 for(var v=0;v<s.videoTracks.numTracks;v++)r.push('V'+(v+1)+':'+s.videoTracks[v].clips.numItems);
 var result=p.save();if(result!==true&&result!==0)throw Error('save failed '+result);
 return r.join('|');
})()
