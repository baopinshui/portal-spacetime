(function(){
var p=app.project,s=p.activeSequence,T=4233600000,d='D:/传送门/tmp/chapter-eight-weyl-recall/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('wrong project');
var pos=s.getPlayerPosition().ticks,r=[pos/T,s.end/T,s.getInPoint(),s.getOutPoint(),s.sequenceID];
for(var mode=0;mode<2;mode++){var tracks=mode?s.audioTracks:s.videoTracks;
for(var v=0;v<tracks.numTracks;v++){var tr=tracks[v],cl=tr.clips;
for(var i=0;i<cl.numItems;i++){var c=cl[i],a=c.start.ticks/T,b=c.end.ticks/T;if((b>144181&&a<145173 || b>135130&&a<135260)){r.push([(mode?'A':'V')+(v+1),c.name,a,b,c.inPoint.ticks/T,c.outPoint.ticks/T,c.disabled,c.projectItem.getMediaPath(),c.isSelected()]);if(a<140000){var op=c.components[0].properties[0];try{r.push(['opacity',op.displayName,op.getValue(),op.isTimeVarying(),op.getKeys()]);if(op.isTimeVarying()){var keys=op.getKeys();for(var u=0;u<keys.length;u++)r.push([keys[u].ticks/T,op.getValueAtKey(keys[u])]);}}catch(e){}}}}}}
return r.join('\n');})()
