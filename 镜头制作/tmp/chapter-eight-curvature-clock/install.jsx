(function () {
    var project = app.project, sequence = project.activeSequence, ticks = 4233600000;
    var dir = 'D:/传送门/tmp/chapter-eight-curvature-clock/', media = 'D:/传送门/剪辑/视频/';
    if (!sequence || sequence.name !== '传送门' || Number(sequence.timebase) !== ticks ||
        project.path !== File('D:/传送门/剪辑/传送门.prproj').fsName) throw Error('项目或序列不符');
    var file = File(dir + 'edits.json'); file.encoding='UTF-8';
    if (!file.open('r')) throw Error('未找到已核对的渲染清单');
    var sourceRows = [[129744, 129768, "第八节_等距描线接双门左推.mp4", "", 1], [129768, 130033, "第八节_门内曲率与双门走时.mp4", "", 0]]; file.close(); var rows=[]; for (var n=0;n<sourceRows.length;n++){var x=sourceRows[n]; rows.push([x[4],x[0],x[1],x[2]]);}
    var begin = rows[0][1], end = rows[rows.length-1][2], masters=[], inserted=[];
    function frame(t) { return Math.round(Number(t.ticks)/ticks); }
    function clips(v,a,b) {
        var list=sequence.videoTracks[v].clips, found=[];
        for (var j=0;j<list.numItems;j++) if(frame(list[j].start)<b && frame(list[j].end)>a) found.push(list[j]);
        return found;
    }
    function matches(c,row) {
        return c && frame(c.start)===row[1] && frame(c.end)===row[2] && frame(c.inPoint)===0 &&
            frame(c.outPoint)===row[2]-row[1] && c.projectItem.getMediaPath()===File(media+row[3]).fsName && !c.disabled;
    }
    function save() { var r=project.save(); if(r!==true && r!==0) throw Error('保存失败'); }
    var previous=clips(0,begin-1,129768);
    if(previous.length!==1 || frame(previous[0].end)!==129768 || previous[0].projectItem.getMediaPath()!==File(media+'第八节_等距描出第二条世界线.mp4').fsName) throw Error('前一镜剪点变动');
    if(frame(previous[0].start)!==129490||frame(previous[0].outPoint)!==278||previous[0].disabled)throw Error('前一镜有变');
    var already=true;
    for(var i=0;i<rows.length;i++){
        var row=rows[i], here=clips(row[0],row[1],row[2]);
        if(here.length!==1 || !matches(here[0],row))already=false;
    }
    if(already)return '已经在当前剪点';
    for(var v=0;v<sequence.videoTracks.numTracks;v++) if(clips(v,v===0?129768:begin,end).length) throw Error('目标区间已有编辑 V'+(v+1));
    var cursor=sequence.getPlayerPosition().ticks;
    save(); var backup=File(dir+'before.prproj');
    if(backup.exists || !File(project.path).copy(backup.fsName))throw Error('备份失败');
    for(i=0;i<rows.length;i++){
        row=rows[i]; var path=File(media+row[3]);
        if(!path.exists)throw Error('缺少素材 '+row[3]);
        var hits=project.rootItem.findItemsMatchingMediaPath(path.fsName,1);
        if(!hits.length){project.importFiles([path.fsName],true,project.rootItem,false); hits=project.rootItem.findItemsMatchingMediaPath(path.fsName,1);}
        if(hits.length!==1 || frame(hits[0].getInPoint(1))!==0 || frame(hits[0].getOutPoint(1))!==row[2]-row[1])throw Error('时长不符 '+row[3]);
        masters.push(hits[0]);
    }
    try{
        for(i=0;i<rows.length;i++){
            row=rows[i];sequence.videoTracks[row[0]].overwriteClip(masters[i],String(row[1]*ticks));
            here=clips(row[0],row[1],row[2]);
            for(var j=0;j<here.length;j++)if(here[j].projectItem.nodeId===masters[i].nodeId)inserted.push(here[j]);
            if(here.length!==1 || !matches(here[0],row))throw Error('时间线与素材不符 '+row[3]);
        }
        sequence.setPlayerPosition(cursor);save();
    }catch(e){
        for(i=inserted.length-1;i>=0;i--)inserted[i].remove(false,false);
        sequence.setPlayerPosition(cursor);save();throw e;
    }
    return '已保存 '+begin+'..'+end+'，新增转场与双钟素材 '+rows.length+' 段';
})()
