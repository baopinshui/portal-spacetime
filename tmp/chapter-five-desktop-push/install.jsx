(function () {
    var p=app.project, s=p.activeSequence, T=4233600000;
    var file=File('D:/传送门/剪辑/传送门.prproj'),work='D:/传送门/tmp/chapter-five-desktop-push/';
    var media=File('D:/传送门/剪辑/视频/第五节_绿板桌面从右侧推入.mp4');
    var before=File(work+'before.prproj'), start=74529, end=74765;
    if (!s || s.name!=='传送门' || Number(s.timebase)!==T || p.path!==file.fsName) throw Error('工程有变');
    var track=s.videoTracks[0], joined=false;
    for(var i=0;i<track.clips.numItems;i++){
        var c=track.clips[i], a=c.start.ticks/T,b=c.end.ticks/T;
        if(a===72564 && b===start && c.projectItem.getMediaPath()===File('D:/传送门/剪辑/视频/第五节_双门俯视下降合镜与升格_20分17秒起升格.mp4').fsName)joined=true;
        if(a<end && b>start)throw Error('已有内容');
    }
    if(!joined || !media.exists || before.exists)throw Error('前镜头、素材或备份状态有变');
    function save(){var r=p.save();if(r!==0 && r!==true)throw Error('保存失败');}
    var pos=s.getPlayerPosition().ticks;
    save();if(!file.copy(before.fsName))throw Error('备份失败');
    var items=p.rootItem.findItemsMatchingMediaPath(media.fsName,1);
    if(!items.length){p.importFiles([media.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(media.fsName,1);}
    if(items.length!==1 || items[0].getOutPoint(1).ticks/T!==end-start)throw Error('素材时长不符');
    var placed=null;
    try{
        track.overwriteClip(items[0],String(T*start));
        for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];if(c.start.ticks/T===start && c.projectItem.nodeId===items[0].nodeId)placed=c;}
        if(!placed || placed.end.ticks/T!==end || placed.inPoint.ticks/T!==0 || placed.outPoint.ticks/T!==end-start)throw Error('剪辑点不符');
        s.setPlayerPosition(pos);save();
    }catch(e){if(placed)placed.remove(false,false);s.setPlayerPosition(pos);save();throw e;}
    return 'Installed desktop '+start+'..'+end+' at playhead '+pos/T;
})();
