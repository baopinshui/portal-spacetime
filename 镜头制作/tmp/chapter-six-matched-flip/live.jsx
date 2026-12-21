(function(){
 var s=app.project.activeSequence,T=4233600000,rows=[s.name,s.getPlayerPosition().ticks/T];
 for(var v=0;v<s.videoTracks.numTracks;v++){var tr=s.videoTracks[v];for(var i=0;i<tr.clips.numItems;i++){
  var c=tr.clips[i];if(c.start.ticks/T<99299&&c.end.ticks/T>97353)rows.push([v,c.name,c.start.ticks/T,c.end.ticks/T]);
 }}return rows.join(' / ');
})();
