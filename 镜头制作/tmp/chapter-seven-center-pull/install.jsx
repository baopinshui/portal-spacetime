(function(){
    var project=app.project, seq=project.activeSequence, tick=4233600000;
    var root='D:/传送门/', folder=root+'tmp/chapter-seven-center-pull/';
    var start=113147, end=start+300;
    var files=['第七节_从方块顶面拉远看相对论性介质正中翻转.mp4','第七节_介质正中翻转_场景参数与应力色标.mov'];
    if(project.path!==File(root+'剪辑/传送门.prproj').fsName || !seq || seq.name!=='传送门' || Number(seq.timebase)!==tick)throw Error('工程或序列有变');
    function save(){var result=project.save();if(result!==true && result!==0)throw Error('保存失败');}
    function at(v,frame){var clips=seq.videoTracks[v].clips;for(var i=0;i<clips.numItems;i++)if(clips[i].start.ticks/tick===frame)return clips[i];return null;}
    var prev=at(0,112948);
    if(!prev || prev.end.ticks/tick!==start || prev.projectItem.getMediaPath()!==File(root+'剪辑/视频/第七节_共动方块振动平息与应力词组.mp4').fsName)throw Error('上一镜已改变');
    for(var v=0;v<seq.videoTracks.numTracks;v++){
        var list=seq.videoTracks[v].clips;
        for(var j=0;j<list.numItems;j++)if(list[j].start.ticks/tick<end && list[j].end.ticks/tick>start)throw Error('区间已使用 '+list[j].name);
    }
    var cursor=seq.getPlayerPosition().ticks,items=[],placed=[];
    save();var backup=File(folder+'before.prproj');
    if(!backup.exists && !File(project.path).copy(backup.fsName))throw Error('备份失败');
    for(v=0;v<files.length;v++){
        var file=File(root+'剪辑/视频/'+files[v]),matches=project.rootItem.findItemsMatchingMediaPath(file.fsName,1);
        if(!file.exists)throw Error('缺少素材');
        if(!matches.length){if(!project.importFiles([file.fsName],true,project.rootItem,false))throw Error('导入失败');matches=project.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
        if(matches.length!==1 || matches[0].getInPoint(1).ticks/tick!==0 || matches[0].getOutPoint(1).ticks/tick!==300)throw Error('素材时长不符');
        items.push(matches[0]);
    }
    try{
        for(v=0;v<items.length;v++){
            seq.videoTracks[v].overwriteClip(items[v],String(start*tick));
            var c=at(v,start);if(!c || c.projectItem.nodeId!==items[v].nodeId)throw Error('插入失败');placed.push(c);
            if(c.end.ticks/tick!==end)throw Error('出点不符');
        }
        seq.setPlayerPosition(cursor);save();
    }catch(e){
        for(j=placed.length-1;j>=0;j--)placed[j].remove(false,false);
        seq.setPlayerPosition(cursor);save();throw e;
    }
    return 'V1 scene / V2 parameters, '+start+'..'+end;
})()
