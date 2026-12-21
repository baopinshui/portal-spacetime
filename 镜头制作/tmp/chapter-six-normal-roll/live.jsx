(function(){
  var s=app.project.activeSequence,T=4233600000,rows=[];
  for(var j=0;j<s.videoTracks.numTracks;j++){var tr=s.videoTracks[j];for(var i=0;i<tr.clips.numItems;i++){
    var c=tr.clips[i],a=c.start.ticks/T,b=c.end.ticks/T;if(a>=96985||b<=96244)continue;
    var row=[j,c.name,a,b];if(j===1){var prop=c.components[0].properties[0],ks=prop.getKeys();
      for(var l=0;l<ks.length;l++)row.push([(Number(ks[l].ticks)-Number(c.inPoint.ticks))/T,prop.getValueAtTime(ks[l])]);}
    rows.push(row);
  }}return rows.join(' / ');
})();
