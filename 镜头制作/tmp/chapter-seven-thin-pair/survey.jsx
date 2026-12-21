(function(){var p=app.project,s=p.activeSequence,T=Number(s.timebase),res=[];for(var v=0;v<s.videoTracks.numTracks;v++){
var a=s.videoTracks[v].clips;for(var j=0;j<a.numItems;j++){var c=a[j],lo=Math.round(Number(c.start.ticks)/T),hi=Math.round(Number(c.end.ticks)/T);if(hi>119104&&lo<120520)res.push([v,lo,hi,c.name,c.projectItem.getMediaPath()]);}}
return JSON.stringify([s.name,p.path,res]);})()

