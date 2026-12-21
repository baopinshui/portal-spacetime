(function () {
    var root='D:/传送门/', folder=root+'tmp/chapter-seven-impact-timing/';
    var project=app.project, seq=project.activeSequence, tick=4233600000;
    var file=File(root+'剪辑/传送门.prproj'), backup=File(folder+'before.prproj');
    if (!seq || seq.name!=='传送门' || project.path!==file.fsName || Number(seq.timebase)!==tick || backup.exists) throw Error('工程或备份状态有变');
    function time(f) {var t=new Time();t.ticks=String(f*tick);return t;}
    function at(f) {
        var clips=seq.videoTracks[0].clips;
        for(var i=0;i<clips.numItems;i++) if (Number(clips[i].start.ticks)===f*tick) return clips[i];
        throw Error('找不到片段 '+f);
    }
    function save() {var n=project.save();if(n!==0 && n!==true)throw Error('保存失败');}
    function path(name) {return File(root+'剪辑/视频/'+name+'.mp4');}
    var next=at(108551), nextId=next.projectItem.nodeId;
    if(next.end.ticks/tick!==108907 || next.projectItem.getMediaPath()!==path('第七节_凝胶飞远与回望空门').fsName)throw Error('后镜头位置已变更');
    var edits=[
        [107400,107826,107826,'第六节_双门竖直环绕与俯冲准备','第六节_双门环绕接实时俯冲'],
        [107826,108345,108143,'第七节_俯冲切入与材料坐标标题','第七节_俯冲断面与标题升格']
    ], jobs=[],done=[],pos=seq.getPlayerPosition().ticks;
    for (var j=0;j<edits.length;j++) {
        var row=edits[j], clip=at(row[0]), item=clip.projectItem, old=path(row[3]), media=path(row[4]);
        if (!media.exists || !old.exists || !item.canChangeMediaPath() || item.getMediaPath()!==old.fsName || clip.end.ticks/tick!==row[1] || Number(clip.inPoint.ticks)!==0 || clip.outPoint.ticks/tick!==row[1]-row[0])throw Error('原片段有变 '+row[3]);
        var count=0;
        for(var si=0;si<project.sequences.numSequences;si++) {
            var sq=project.sequences[si];
            for(var vi=0;vi<sq.videoTracks.numTracks;vi++) {
                var cs=sq.videoTracks[vi].clips;
                for (var n=0;n<cs.numItems;n++) if(cs[n].projectItem && cs[n].projectItem.nodeId===item.nodeId) count++;
            }
        }
        if (j===0 && count!==1) throw Error('前镜素材被其它镜头共用');
        jobs.push({clip:clip,item:item,row:row,old:old,fresh:media,clipName:clip.name,itemName:item.name});
    }
    var hold=at(108345),holdId=hold.nodeId;
    if (hold.projectItem.nodeId!==jobs[1].item.nodeId || hold.inPoint.ticks/tick!==519 || hold.end.ticks/tick!==108551) throw Error('标题停留段有变');
    save();if(!file.copy(backup.fsName))throw Error('无法备份工程');
    try {
        for (j=0;j<jobs.length;j++) {
            var z=jobs[j], r=z.row;done.push(z);
            if (j===1) {
                var matches=project.rootItem.findItemsMatchingMediaPath(z.fresh.fsName,1);
                if (!matches.length) {project.importFiles([z.fresh.fsName],true,project.rootItem,false);matches=project.rootItem.findItemsMatchingMediaPath(z.fresh.fsName,1);}
                if (matches.length!==1 || matches[0].getOutPoint(1).ticks/tick!==r[2]-r[0])throw Error('标题素材时长错误');
                z.clip.end=time(r[2]);
                seq.videoTracks[0].overwriteClip(matches[0],String(r[0]*tick));
                var title=at(r[0]);
                if (title.projectItem.nodeId!==matches[0].nodeId || title.end.ticks/tick!==r[2] || title.outPoint.ticks/tick!==317 || at(108345).nodeId!==holdId)throw Error('标题写入失败');
                continue;
            }
            z.item.changeMediaPath(z.fresh.fsName,true);
            if (z.item.getMediaPath()!==z.fresh.fsName || z.clip.end.ticks/tick!==r[2] || z.clip.outPoint.ticks/tick!==r[2]-r[0] || z.clip.start.ticks/tick!==r[0])throw Error('非波纹修剪或重连失败 '+r[3]);
            z.item.name=r[4]+'.mp4';if(z.clipName===r[3]+'.mp4')z.clip.name=z.item.name;
        }
        if (at(108551).projectItem.nodeId!==nextId || next.end.ticks/tick!==108907) throw Error('后续片段变动');
        seq.setPlayerPosition(pos);save();
    } catch (err) {
        for (j=done.length-1;j>=0;j--) {
            z=done[j];
            if (j===1) {
                var earlier=at(z.row[0]);
                if (earlier.projectItem.nodeId!==z.item.nodeId) {
                    z.item.setOutPoint(String((z.row[1]-z.row[0])*tick),4);
                    try {seq.videoTracks[0].overwriteClip(z.item,String(z.row[0]*tick));} finally {z.item.clearOutPoint(4);}
                } else earlier.end=time(z.row[1]);
                continue;
            }
            z.item.changeMediaPath(z.old.fsName,true);
            z.clip.name=z.clipName;z.item.name=z.itemName;
        }
        seq.setPlayerPosition(pos);save();throw err;
    }
    return 'Recut 107826..108143; following shot at 108551.';
})();
