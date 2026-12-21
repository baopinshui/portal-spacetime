(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),r=[];
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 for(var n=0;n<2;n++){
  var tracks=n?s.audioTracks:s.videoTracks;
  for(var i=0;i<tracks.numTracks;i++)for(var j=0;j<tracks[i].clips.numItems;j++){
   var c=tracks[i].clips[j],a=c.start.ticks/T,b=c.end.ticks/T;
   if(n===0&&i===0&&((a===47094&&b===48357)||(a===48357&&b===49416)))continue;
   var path=c.projectItem?c.projectItem.getMediaPath():'';
   r.push([n,i,a,b,c.inPoint.ticks,c.outPoint.ticks,path].join('|'));
  }
 }
 return r.join('\n');
})()
