(function(){
var p=app.project,s=p.activeSequence,T=4233600000;
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('wrong project');
var r=[s.getPlayerPosition().ticks/T,s.end/T,s.getInPoint(),s.getOutPoint(),s.sequenceID];
for(var v=0;v<s.videoTracks.numTracks;v++){var tr=s.videoTracks[v],cl=tr.clips;
for(var i=0;i<cl.numItems;i++){var c=cl[i],a=c.start.ticks/T,b=c.end.ticks/T;if(b>102620&&a<103530){r.push(['V'+(v+1),c.name,a,b,c.inPoint.ticks/T,c.outPoint.ticks/T,c.disabled,c.projectItem.getMediaPath(),c.isSelected()]);
for(var j=0;j<c.components.numItems;j++){var f=c.components[j];for(var u=0;u<f.properties.numItems;u++){var val=f.properties[u];if(!val.isTimeVarying())continue;
var keys=val.getKeys();if(keys&&keys.length){var t=[];for(var n=0;n<keys.length;n++){var at=a+Number(keys[n].ticks)/T-c.inPoint.ticks/T;
if(at>102580)t.push([at,val.getValueAtKey(keys[n])]);}if(t.length)r.push([f.matchName,val.displayName,t]);}}}
}}}return r.join('\n');})()
