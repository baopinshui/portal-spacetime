(function(){
var p=app.project,s=p.activeSequence,T=4233600000;
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==T)throw Error('工程不符');
var res=[s.name,s.getPlayerPosition().ticks/T,s.getInPoint(),s.getOutPoint()];
for(var v=0;v<s.videoTracks.numTracks;v++){
    var items=s.videoTracks[v].clips;
    for(var i=0;i<items.numItems;i++){
        var c=items[i];if(c.start.ticks/T>=124060||c.end.ticks/T<=123300)continue;
        res.push([v+1,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T,c.getSpeed(),c.projectItem.getMediaPath(),c.disabled].join(' '));
    }
}
return res.join('\n');
})()
