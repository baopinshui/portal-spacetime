(function(){
    var project=app.project,seq=project.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-seven-display-fix/';
    var projectFile=File('D:/传送门/剪辑/传送门.prproj');
    if(!seq||seq.name!=='传送门'||Number(seq.timebase)!==T||project.path!==projectFile.fsName)throw Error('工程有变');
    var manifest=File(dir+'manifest.json');manifest.encoding='UTF-8';if(!manifest.open('r'))throw Error('素材表读取失败');
    var rows=JSON.parse(manifest.read());manifest.close();if(rows.length!==20)throw Error('素材数不符');
    var refs={},work=[];
    for(var j=0;j<project.sequences.numSequences;j++){
        var s=project.sequences[j];
        for(var v=0;v<s.videoTracks.numTracks;v++){
            var cs=s.videoTracks[v].clips;
            for(var i=0;i<cs.numItems;i++){
                var c=cs[i];if(!c.projectItem)continue;
                var key=c.projectItem.nodeId;refs[key]=(refs[key]||0)+1;
            }
        }
    }
    function frame(t){return Math.round(Number(t.ticks)/T);}
    function save(){var z=project.save();if(z!==true&&z!==0)throw Error('工程保存失败');}
    for(var j=0;j<rows.length;j++){
        var r=rows[j],old=File(r[4]),fresh=File(r[5]),cs=seq.videoTracks[r[0]].clips,found=null;
        if(!fresh.exists)throw Error('缺少素材 '+r[5]);
        for(var i=0;i<cs.numItems;i++){var clip=cs[i];if(frame(clip.start)===r[1]){if(found)throw Error('叠片');found=clip;}}
        if(!found||frame(found.end)!==r[2]||frame(found.inPoint)!==r[3]||frame(found.outPoint)!==r[2]-r[1]+r[3])throw Error('剪点已变 '+r[1]);
        var item=found.projectItem;
        if(item.getMediaPath()===fresh.fsName)continue;
        if(item.getMediaPath()!==old.fsName||refs[item.nodeId]!==1||!item.canChangeMediaPath())throw Error('原素材引用有变 '+r[1]);
        work.push({item:item,clip:found,row:r,old:old,fresh:fresh});
    }
    if(!work.length)return '已全部重连';
    save();var backup=File(dir+'显示曲线修正前.prproj');if(!backup.exists&&!projectFile.copy(backup.fsName))throw Error('备份失败');
    var attempted=[];
    try {
        for(var j=0;j<work.length;j++){
            var a=work[j];attempted.push(a);a.item.changeMediaPath(a.fresh.fsName,true);
            if(a.item.getMediaPath()!==a.fresh.fsName||frame(a.clip.start)!==a.row[1]||frame(a.clip.end)!==a.row[2]||frame(a.clip.inPoint)!==a.row[3]||frame(a.clip.outPoint)!==a.row[2]-a.row[1]+a.row[3])throw Error('重新链接校验失败 '+a.row[1]);
        }
        save();
    } catch(e){
        for(var j=attempted.length-1;j>=0;j--){var a=attempted[j];a.item.changeMediaPath(a.old.fsName,true);}
        save();throw e;
    }
    return '已换入 '+work.length+' 段修正画面，已保存';
})()
