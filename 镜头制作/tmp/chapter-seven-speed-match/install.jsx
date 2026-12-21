(function () {
    var root='D:/传送门/',dir=root+'tmp/chapter-seven-speed-match/',p=app.project,s=p.activeSequence,T=4233600000;
    var pf=File(root+'剪辑/传送门.prproj'),backup=File(dir+'preinstall.prproj');
    if (!s||s.name!=='传送门'||p.path!==pf.fsName||Number(s.timebase)!==T||backup.exists)throw Error('工程、序列或安装状态已变');
    var media=root+'剪辑/视频/',oldTitle='第七节_俯冲断面与标题升格';
    var edits=[
        [107400,107826,'第六节_双门环绕接实时俯冲',1,0,'第六节_回望双门至俯冲中途'],
        [107826,107910,oldTitle,1,0,'第七节_俯冲接近断面'],
        [107910,107957,oldTitle,.601,84,'第七节_切入与升格'],
        [107957,108060,oldTitle,205/103,112,'第七节_断面标题近景'],
        [108060,108297,'第七节_凝胶飞远与回望空门',1.5,0,'第七节_飞远后回望门面']
    ];
    function at(f) {
        var cs=s.videoTracks[0].clips;
        for(var j=0;j<cs.numItems;j++)if(Number(cs[j].start.ticks)===f*T)return cs[j];
        throw Error('缺少目标片段 '+f);
    }
    function save(){var result=p.save();if(result!==0&&result!==true)throw Error('保存失败');}
    var jobs=[],v=s.videoTracks[0],pos=s.getPlayerPosition().ticks;
    for (var k=0;k<edits.length;k++) {
        var r=edits[k],old=at(r[0]),src=File(media+r[2]+'.mp4'),next=File(media+r[5]+'.mp4');
        if (!next.exists||old.projectItem.getMediaPath()!==src.fsName||old.end.ticks/T!==r[1]||Math.abs(old.getSpeed()-r[3])>0.000001||
            Math.abs(old.inPoint.ticks/T*r[3]-r[4])>.01||old.isSpeedReversed())throw Error('用户剪辑状态有变 '+r[0]);
        jobs.push({row:r,newFile:next,selected:old.isSelected()});
    }
    save();if(!pf.copy(backup.fsName))throw Error('无法备份');
    for(k=0;k<jobs.length;k++) {
        var job=jobs[k],f=job.newFile;
        var items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
        if(!items.length){p.importFiles([f.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
        if(items.length!==1||Number(items[0].getInPoint(1).ticks)!==0||items[0].getOutPoint(1).ticks/T!==job.row[1]-job.row[0])throw Error('素材时长不符 '+f.displayName);
        job.item=items[0];
    }
    try {
        for (k=0;k<jobs.length;k++) {
            job=jobs[k];r=job.row;
            v.overwriteClip(job.item,String(r[0]*T));
            var c=at(r[0]);
            if(c.end.ticks/T!==r[1]||c.projectItem.nodeId!==job.item.nodeId||c.getSpeed()!==1||Number(c.inPoint.ticks)!==0||c.outPoint.ticks/T!==r[1]-r[0])throw Error('替换校验失败 '+r[0]);
            if(job.selected)c.setSelected(true,false);
        }
    } finally {s.setPlayerPosition(pos);}
    save();
    return 'Installed five 60 fps masters at original cut positions, including 107826 107910 107957 108060. End 108297.';
})();
