(function(){var s=app.project.activeSequence, T=4233600000,ret=[];
if(!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('sequence');
for(var t=0;t<3;t++){var cl=s.videoTracks[t].clips;
for(var i=0;i<cl.numItems;i++){var c=cl[i];if(c.start.ticks/T>98492||c.end.ticks/T<=98492)continue;
ret.push(c.name);for(var a=0;a<c.components.numItems;a++){var cmp=c.components[a];ret.push(cmp.matchName);
if(cmp.matchName!='AE.ADBE Motion')continue;
for(var j=0;j<cmp.properties.numItems;j++){var pr=cmp.properties[j];ret.push(pr.displayName+'='+pr.getValue()+' varying='+pr.isTimeVarying());}}}}
return ret.join(' | ');})()
