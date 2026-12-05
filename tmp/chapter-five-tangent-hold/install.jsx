(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,start=62020,end=62154;
    var project=File('D:/传送门/剪辑/传送门.prproj'),backup=File('D:/传送门/tmp/chapter-five-tangent-hold/before.prproj');
    var previous=File('D:/传送门/剪辑/视频/第五节_沿切线回到惯性门度规.mp4');
    var file=File('D:/传送门/剪辑/视频/第五节_惯性门沿切线续行与公式淡出.mp4');
    if(p.path!==project.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||!file.exists)throw Error('工程或素材不符');
    var tr=s.videoTracks[0],joined=false,pos=s.getPlayerPosition().ticks;
    for(var j=0;j<tr.clips.numItems;j++){
        var c=tr.clips[j],a=c.start.ticks/T,b=c.end.ticks/T;
        if(a===61716&&b===start&&c.projectItem.getMediaPath()===previous.fsName)joined=true;
        if(a<end&&b>start)throw Error('剪辑区间已占用');
    }
    if(!joined||backup.exists)throw Error('前一镜或备份状态有变');
    function save(){var result=p.save();if(result!==true&&result!==0)throw Error('保存失败');}
    save();if(!project.copy(backup.fsName))throw Error('备份失败');
    var items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
    if(!items.length){p.importFiles([file.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
    if(items.length!==1||items[0].getOutPoint(1).ticks/T!==end-start)throw Error('素材帧数不符');
    var added=null;
    try{
        tr.overwriteClip(items[0],String(start*T));
        for(var j=0;j<tr.clips.numItems;j++){
            var c=tr.clips[j];if(c.start.ticks/T===start&&c.projectItem.nodeId===items[0].nodeId)added=c;
        }
        if(!added||added.inPoint.ticks/T!==0||added.end.ticks/T!==end||added.outPoint.ticks/T!==end-start)throw Error('入出点不符');
        s.setPlayerPosition(pos/T>=start&&pos/T<end?pos:String(start*T));
        save();
    }catch(e){if(added)added.remove(false,false);s.setPlayerPosition(pos);save();throw e;}
    return 'INSTALLED '+added.projectItem.getMediaPath()+' '+added.start.ticks/T+' '+added.end.ticks/T;
})();
