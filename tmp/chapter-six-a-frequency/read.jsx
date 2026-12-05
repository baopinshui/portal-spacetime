(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,a=[];
 for(var n=0;n<s.videoTracks.numTracks;n++){
 var tr=s.videoTracks[n];for(var i=0;i<tr.clips.numItems;i++){
 var c=tr.clips[i];if(c.end.ticks/T>=78596&&c.start.ticks/T<79898)a.push([n,c.name,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T].join(" "));
 }}
 return [p.path,s.name,s.timebase,s.getPlayerPosition().ticks/T].join(" ")+" | "+a.join(" | ");
})();



