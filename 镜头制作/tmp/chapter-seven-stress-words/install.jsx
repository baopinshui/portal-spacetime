(function(){
    var project = app.project, seq = project.activeSequence, tick = 4233600000;
    var root = 'D:/传送门/', stage = root+'tmp/chapter-seven-stress-words/';
    var files = ['第七节_弹性方块加速推进与应力文字.mp4','第七节_共动方块逐词显现有限元介质数值计算.mp4'];
    var cut = [112657,112948,113147], count = files.length, media = [], added = [];
    if(project.path !== File(root+'剪辑/传送门.prproj').fsName || !seq || seq.name !== '传送门' || seq.timebase != tick)throw Error('序列不符');
    function clipAt(track, frame){
        var clips = track.clips;
        for(var j=0;j<clips.numItems;j++)if(clips[j].start.ticks/tick===frame)return clips[j];
        return null;
    }
    function save(){
        var r=project.save();
        if(r!==true && r!==0)throw Error('保存失败');
    }
    var tr=seq.videoTracks[0], prev=clipAt(tr,112379);
    if(!prev || prev.end.ticks/tick!==cut[0] || prev.name.indexOf('尘埃散开与弹性方块应力传播')<0)throw Error('上一镜接缝改变');
    for(var v=0;v<seq.videoTracks.numTracks;v++){
        var list=seq.videoTracks[v].clips;
        for(var j=0;j<list.numItems;j++){
            var c=list[j];
            if(c.start.ticks/tick<cut[count] && c.end.ticks/tick>cut[0])throw Error('区间已有视频 '+c.name);
        }
    }
    var playhead=seq.getPlayerPosition().ticks;
    save();
    var backup=File(stage+'before.prproj');
    if(!backup.exists && !File(project.path).copy(backup.fsName))throw Error('备份失败');
    for(var i=0;i<count;i++){
        var file=File(root+'剪辑/视频/'+files[i]);
        if(!file.exists)throw Error('缺少 '+files[i]);
        var matches=project.rootItem.findItemsMatchingMediaPath(file.fsName,1);
        if(!matches.length){
            if(!project.importFiles([file.fsName],true,project.rootItem,false))throw Error('导入失败');
            matches=project.rootItem.findItemsMatchingMediaPath(file.fsName,1);
        }
        if(matches.length!==1 || matches[0].getInPoint(1).ticks/tick!==0 || matches[0].getOutPoint(1).ticks/tick!==cut[i+1]-cut[i])throw Error('源时长不符 '+files[i]);
        media.push(matches[0]);
    }
    try{
        for(i=0;i<count;i++){
            tr.overwriteClip(media[i],String(cut[i]*tick));
            c=clipAt(tr,cut[i]);
            if(!c || c.projectItem.nodeId!==media[i].nodeId)throw Error('时间线插入失败');
            added.push(c);
            if(c.end.ticks/tick!==cut[i+1])throw Error('出点不符');
        }
        seq.setPlayerPosition(playhead);
        save();
    }catch(e){
        for(i=added.length-1;i>=0;i--)added[i].remove(false,false);
        seq.setPlayerPosition(playhead);save();throw e;
    }
    return 'V1 '+cut.join(' / ');
})()
