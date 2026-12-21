(function(){var s=app.project.activeSequence,T=4233600000,out=[s.name,s.getPlayerPosition().ticks/T];
for(var v=0;v<s.videoTracks.numTracks;v++){var tr=s.videoTracks[v];for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];
if(c.start.ticks/T<97355&&c.end.ticks/T>96244){var row=[v,c.name,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T];
if(v===1&&c.start.ticks/T===96245){var op=c.components[0].properties[0];row.push(op.displayName,op.isTimeVarying()?op.getKeys().length:op.getValue());}out.push(row);}}}
return out.join(' / ');})();
