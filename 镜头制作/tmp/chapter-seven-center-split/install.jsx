(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,w='D:/传送门/tmp/chapter-seven-center-split/',media='D:/传送门/剪辑/视频/';
    var cue=113562,full=113598,end=113958,oldEnd=113565;
    var rows=[[2,cue,full,'第七节_从下上推双机位.mp4'],[3,cue,full,'第七节_上推双机位参数与应力色标.mov'],
              [0,full,end,'第七节_双机位重看介质方块出射.mp4'],[1,full,end,'第七节_双机位介质参数与应力色标.mov']];
    var old=['第七节_介质正中翻转_到位后全景五秒.mp4','第七节_介质正中翻转_全景五秒参数与应力色标.mov'];
    if(!p||!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('活动工程不符');
    function time(t){return Number(t.ticks)/T;}
    function save(){var r=p.save();if(r!==0&&r!==true)throw Error('工程保存失败');}
    function inRange(v){var list=s.videoTracks[v].clips,out=[];for(var i=0;i<list.numItems;i++){var c=list[i];if(time(c.start)<end&&time(c.end)>cue)out.push(c);}return out;}
    function itemAt(row){var set=inRange(row[0]);for(var j=0;j<set.length;j++){var c=set[j];if(time(c.start)===row[1]&&c.projectItem.getMediaPath()===File(media+row[3]).fsName)return c;}return null;}
    var cursor=s.getPlayerPosition().ticks;
    for(var v=0;v<s.videoTracks.numTracks;v++){
        var list=inRange(v);
        if(v<2){var c=list[0];if(list.length!==1||time(c.start)!==113265||time(c.end)!==oldEnd||c.projectItem.getMediaPath()!==File(media+old[v]).fsName)throw Error('源镜头或后续剪点有变 '+v);}
        else if(list.length)throw Error('目标区间已在使用 V'+(v+1));
    }
    save();var backup=File(w+'编辑前.prproj');if(!backup.exists&&!File(p.path).copy(backup.fsName))throw Error('备份失败');
    var items=[];
    for(var i=0;i<rows.length;i++){var row=rows[i],f=File(media+row[3]);
        if(!f.exists)throw Error('缺少成片 '+row[3]);
        var hits=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
        if(!hits.length){if(!p.importFiles([f.fsName],true,p.rootItem,false))throw Error('导入失败');hits=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
        if(hits.length!==1||time(hits[0].getInPoint(1))!==0||time(hits[0].getOutPoint(1))!==row[2]-row[1])throw Error('时长不符 '+row[3]);items.push(hits[0]);
    }
    try{for(i=0;i<rows.length;i++){row=rows[i];s.videoTracks[row[0]].overwriteClip(items[i],String(row[1]*T));
        var c=itemAt(row);if(!c||time(c.end)!==row[2]||time(c.inPoint)!==0||time(c.outPoint)!==row[2]-row[1])throw Error('落位异常 '+row[3]);
    }s.setPlayerPosition(cursor);save();}
    catch(e){for(i=rows.length-1;i>=0;i--){var c=itemAt(rows[i]);if(c)c.remove(false,false);}s.setPlayerPosition(cursor);save();throw e;}
    return JSON.stringify({start:cue,full:full,end:end,simulationFrames:end-full,tracks:rows.length,playhead:time(s.getPlayerPosition())});
})()
