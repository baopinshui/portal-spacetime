(function(){
 var seq=app.project.activeSequence,t=Number(seq.timebase),out=[];
 var marks=[16753,121440];
 for(var j=0;j<marks.length;j++){
  var clips=seq.videoTracks[0].clips;
  for(var i=0;i<clips.numItems;i++){
   var clip=clips[i],a=Math.round(Number(clip.start.ticks)/t),b=Math.round(Number(clip.end.ticks)/t);
   if(a<=marks[j]&&b>marks[j])out.push([a,b,clip.projectItem.getMediaPath(),Math.round(Number(clip.inPoint.ticks)/t)]);
  }
 }
 return JSON.stringify(out);
})()
