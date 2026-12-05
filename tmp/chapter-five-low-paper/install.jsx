(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,start=60435,end=60843;
    var project=File('D:/传送门/剪辑/传送门.prproj'), backup=File('D:/传送门/tmp/chapter-five-low-paper/before.prproj');
    var base='D:/传送门/剪辑/视频/';
    var prior=File(base+'门框修复/第五节_双门boost与桌面门慢速随轨转向_白线分屏.mp4');
    var orbit=File(base+'门框修复/第五节_双门boost与桌面双门缓绕_白线分屏.mp4');
    var file=File(base+'第五节_桌面展开与低空纸面.mp4');
    if(p.path!==project.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||!file.exists||!orbit.exists)throw Error('工程或素材不符');
    var tr=s.videoTracks[0], previous=null, pos=s.getPlayerPosition().ticks,uses=0;
    for(var h=0;h<p.sequences.numSequences;h++){
        var seq=p.sequences[h];
        for(var n=0;n<seq.videoTracks.numTracks;n++){
            var clips=seq.videoTracks[n].clips;
            for(var m=0;m<clips.numItems;m++)if(clips[m].projectItem.getMediaPath()===prior.fsName)uses++;
        }
    }
    for(var j=0;j<tr.clips.numItems;j++){
        var c=tr.clips[j],a=c.start.ticks/T,b=c.end.ticks/T;
        if(a===60144&&b===start&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===291&&c.projectItem.getMediaPath()===prior.fsName)previous=c;
        if(a<end&&b>start)throw Error('目标区间已占用');
    }
    if(uses!==1||!previous||!previous.projectItem.canChangeMediaPath()||backup.exists)throw Error('前一镜或备份状态有变');
    function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
    save();if(!project.copy(backup.fsName))throw Error('工程备份失败');
    var items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
    if(!items.length){p.importFiles([file.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
    if(items.length!==1||Number(items[0].getOutPoint(1).ticks)!==(end-start)*T)throw Error('导入素材时长不符');
    var added=null;
    try{
        previous.projectItem.changeMediaPath(orbit.fsName,true);
        if(previous.projectItem.getMediaPath()!==orbit.fsName||previous.end.ticks/T!==start||previous.outPoint.ticks/T!==291)throw Error('前一镜替换失败');
        tr.overwriteClip(items[0],String(start*T));
        for(var j=0;j<tr.clips.numItems;j++){
            var clip=tr.clips[j];
            if(clip.start.ticks/T===start&&clip.projectItem.nodeId===items[0].nodeId)added=clip;
        }
        if(!added||added.inPoint.ticks/T!==0||added.end.ticks/T!==end||added.outPoint.ticks/T!==end-start)throw Error('新镜头剪辑点不符');
        s.setPlayerPosition((pos/T<start||pos/T>=end)?String(start*T):pos);
        save();
    }catch(e){if(added)added.remove(false,false);if(previous.projectItem.getMediaPath()===orbit.fsName)previous.projectItem.changeMediaPath(prior.fsName,true);s.setPlayerPosition(pos);save();throw e;}
    return 'INSTALLED '+start+' '+end+' '+added.projectItem.getMediaPath();
})();
