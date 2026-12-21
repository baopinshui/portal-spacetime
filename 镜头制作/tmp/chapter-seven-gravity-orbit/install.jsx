(function () {
    var project=app.project, sequence=project.activeSequence, tick=4233600000;
    var projectFile=File('D:/传送门/剪辑/传送门.prproj'), media='D:/传送门/剪辑/视频/';
    var before=File('D:/传送门/tmp/chapter-seven-gravity-orbit/剪辑前.prproj');
    if (!sequence || sequence.name!=='传送门' || Number(sequence.timebase)!==tick || project.path!==projectFile.fsName)
        throw Error('当前打开的工程或序列不符');
    var origin=123086,start=123416,join=123707,focus=123867,end=124472;
    var edits=[
        [0,start,end,'第七节_低速双门逆时针环绕与虚焦.mp4'],
        [1,join,focus,'第七节_静止双门参数与重力箭头.mov'],
        [2,focus,end,'第七节_无限下落与单值引力势_原片双窗.mov']
    ];
    function at(f) { var t=new Time(); t.ticks=String(f*tick); return t; }
    function frame(t) { return Math.round(Number(t.ticks)/tick); }
    function interval(v,a,b) {
        var found=[],clips=sequence.videoTracks[v].clips;
        for(var j=0;j<clips.numItems;j++) if(frame(clips[j].start)<b && frame(clips[j].end)>a) found.push(clips[j]);
        return found;
    }
    function matches(clip,row) {
        return clip && frame(clip.start)===row[1] && frame(clip.end)===row[2] &&
            frame(clip.inPoint)===0 && frame(clip.outPoint)===row[2]-row[1] &&
            clip.projectItem.getMediaPath()===File(media+row[3]).fsName && !clip.projectItem.isOffline() && !clip.disabled;
    }
    function save() { var r=project.save(); if(r!==0 && r!==true)throw Error('保存工程失败'); }
    var trimmed=interval(0,origin,start);
    if(trimmed.length!==1 || frame(trimmed[0].start)!==origin || frame(trimmed[0].inPoint)!==0 ||
       trimmed[0].projectItem.getMediaPath()!==File(media+'第七节_匀加速双门与重力对照.mp4').fsName)
        throw Error('原来的低速镜头与检查时不同');
    var base=trimmed[0],i,row,here;
    if(frame(base.end)===start) {
        for(i=0;i<edits.length;i++) {
            row=edits[i];here=interval(row[0],row[1],row[2]);
            if(here.length!==1 || !matches(here[0],row))throw Error('当前局部剪点有未识别的改动');
        }
        return '环绕与双窗均已在线';
    }
    if(frame(base.end)!==join || frame(base.outPoint)!==join-origin)throw Error('原剪点已经改变');
    for(i=0;i<edits.length;i++) {
        row=edits[i];
        if(interval(row[0],i===0?join:row[1],row[2]).length) throw Error('区间已有其他剪辑 '+row[3]);
        if(!File(media+row[3]).exists)throw Error('找不到素材 '+row[3]);
    }
    var pos=sequence.getPlayerPosition().ticks, masters=[], placed=[];
    save();
    if(!before.exists && !projectFile.copy(before.fsName))throw Error('备份失败');
    for(i=0;i<edits.length;i++) {
        row=edits[i];var file=File(media+row[3]);
        var found=project.rootItem.findItemsMatchingMediaPath(file.fsName,1);
        if(!found.length) {
            project.importFiles([file.fsName],true,project.rootItem,false);
            found=project.rootItem.findItemsMatchingMediaPath(file.fsName,1);
        }
        if(found.length!==1 || frame(found[0].getInPoint(1))!==0 ||
           frame(found[0].getOutPoint(1))!==row[2]-row[1])throw Error('导入时长不符 '+row[3]);
        masters.push(found[0]);
    }
    try {
        base.outPoint=at(start-origin); base.end=at(start);
        if(frame(base.end)!==start || frame(base.outPoint)!==start-origin) throw Error('低速镜头尾段剪点不符');
        for(i=0;i<edits.length;i++) {
            row=edits[i];sequence.videoTracks[row[0]].overwriteClip(masters[i],at(row[1]).ticks);
            here=interval(row[0],row[1],row[2]);
            for(var j=0;j<here.length;j++) if(here[j].projectItem.nodeId===masters[i].nodeId)placed.push(here[j]);
            if(here.length!==1 || !matches(here[0],row))throw Error('放置失败 '+row[3]);
        }
        sequence.setPlayerPosition(pos);save();
    } catch(error) {
        for(i=placed.length-1;i>=0;i--) placed[i].remove(false,false);
        base.outPoint=at(join-origin);base.end=at(join);
        sequence.setPlayerPosition(pos);save();throw error;
    }
    return '已保存 D 盘低速版，环绕 '+start+'，前景 '+focus+'..'+end;
})()
