(function(){
var p=app.project,s=p.activeSequence,T=4233600000,r=[p.path,s.name,s.sequenceID,s.timebase,s.end/T,s.getPlayerPosition().ticks/T];
for(var j=0;j<s.audioTracks.numTracks;j++){var tr=s.audioTracks[j];r.push(['A'+(j+1),tr.clips.numItems,tr.isLocked(),tr.isMuted()]);for(var i=0;i<tr.clips.numItems;i++){var c=tr.clips[i];if(c.start.ticks/T<25000)r.push([c.name,c.start.ticks/T,c.end.ticks/T]);}}
for(var j=0;j<p.rootItem.children.numItems;j++){var it=p.rootItem.children[j];if(it.type==2)r.push('bin '+it.name);}
return r.join('\n')})()
