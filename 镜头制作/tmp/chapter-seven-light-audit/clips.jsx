(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),a=[];
 if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('sequence');
 for(var v=0;v<s.videoTracks.numTracks;v++){
 var tr=s.videoTracks[v],clips=tr.clips;
 for(var i=0;i<clips.numItems;i++){
 var c=clips[i],fx=[];for(var k=0;k<c.components.numItems;k++){var cp=c.components[k];fx.push(cp.displayName);}
 a.push([v,Math.round(Number(c.start.ticks)/T),Math.round(Number(c.end.ticks)/T),Math.round(Number(c.inPoint.ticks)/T),c.projectItem.getMediaPath(),fx,tr.isMuted(),c.disabled,c.name]);
 }}
 var f=File('D:/传送门/tmp/chapter-seven-light-audit/active-clips.json');f.encoding='UTF-8';f.open('w');f.write(JSON.stringify(a));f.close();return String(a.length);
})()
