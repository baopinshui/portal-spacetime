(function(){
    var p=app.project,s=p.activeSequence,T=4233600000;
    if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('工程不符');
    var target=File('D:/传送门/剪辑/视频/第八节_胡闹广相闪变传送门.mov').fsName;
    for(var v=0;v<s.videoTracks.numTracks;v++){
        var items=s.videoTracks[v].clips;
        for(var i=0;i<items.numItems;i++){
            var c=items[i];if(c.projectItem.getMediaPath()!==target)continue;
            return [v,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T,c.getSpeed(),s.getPlayerPosition().ticks/T].join(' ');
        }
    }
    throw Error('未找到标题');
})()
