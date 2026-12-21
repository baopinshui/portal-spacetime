(function(){
var p=app.project,s=p.activeSequence,T=Number(s.timebase);
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('工程或序列不符');
var end=Math.round(Number(s.getPlayerPosition().ticks)/T),out=[];
for(var v=0;v<s.videoTracks.numTracks;v++){
 var clips=s.videoTracks[v].clips;
 for(var i=0;i<clips.numItems;i++){var c=clips[i],a=Math.round(Number(c.start.ticks)/T),b=Math.round(Number(c.end.ticks)/T);
 if(b>=121289&&a<Math.max(121290,end))out.push([v,a,b,c.name,c.projectItem.getMediaPath()]);}
}
return JSON.stringify({end:end,clips:out});
})()
