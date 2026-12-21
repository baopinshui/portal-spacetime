(function(){
 var s=app.project.activeSequence,T=Number(s.timebase),out=[];
 if(!s||s.name!=='传送门'||app.project.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('序列不符');
 for(var i=0;i<s.videoTracks.numTracks;i++){
  var c=s.videoTracks[i].clips;
  for(var j=0;j<c.numItems;j++){
   var x=c[j],a=Math.round(Number(x.start.ticks)/T),b=Math.round(Number(x.end.ticks)/T);
   if(b>=120455&&a<121289)out.push([i,a,b,x.name,x.projectItem.getMediaPath()]);
  }
 }
 return JSON.stringify(out);
})()
