(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,base='D:/传送门/剪辑/视频/',work='D:/传送门/tmp/chapter-seven-center-pull/五秒从全景起/';
    var first=113147,cue=113265,oldEnd=113447,end=113565;
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('活动工程不符');
    var originals=['第七节_顶面拉远后固定双门全景.mp4','第七节_介质正中翻转_场景参数与应力色标.mov'];
    var fresh=['第七节_介质正中翻转_到位后全景五秒.mp4','第七节_介质正中翻转_全景五秒参数与应力色标.mov'];
    var items=[],previous=[],cursor=s.getPlayerPosition().ticks;
    function range(v){var clips=s.videoTracks[v].clips,a=[];for(var i=0;i<clips.numItems;i++){var c=clips[i];if(c.start.ticks/T<end&&c.end.ticks/T>first)a.push(c);}return a;}
    function exact(c,a,b,path){return c&&c.start.ticks/T===a&&c.end.ticks/T===b&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===b-a&&c.projectItem.getMediaPath()===File(base+path).fsName;}
    function verify(){for(var v=0;v<2;v++){var r=range(v);if(r.length!==2||!exact(r[0],first,cue,originals[v])||!exact(r[1],cue,end,fresh[v]))throw Error('剪点核对失败，V'+(v+1));}}
    function save(){var result=p.save();if(result!==true&&result!==0)throw Error('保存失败');}
    for(var v=0;v<s.videoTracks.numTracks;v++){var r=range(v);if(v>=2){if(r.length)throw Error('上层还有其它画面');continue;}
        if(r.length!==1||!exact(r[0],first,oldEnd,originals[v]))throw Error('原素材或剪点已有编辑，V'+(v+1));
        previous.push(r[0].projectItem);
    }
    var backup=File(work+'编辑前.prproj');save();if(!backup.exists&&!File(p.path).copy(backup.fsName))throw Error('备份失败');
    for(v=0;v<2;v++){var f=File(base+fresh[v]);if(!f.exists)throw Error('找不到 '+f.name);
        var matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);if(!matches.length){if(!p.importFiles([f.fsName],true,p.rootItem,false))throw Error('导入失败');matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
        if(matches.length!==1||matches[0].getInPoint(1).ticks/T!==0||matches[0].getOutPoint(1).ticks/T!==300)throw Error('新素材时长不符');items.push(matches[0]);
    }
    var started=-1;
    try{for(v=0;v<2;v++){started=v;s.videoTracks[v].overwriteClip(items[v],String(cue*T));}
        verify();s.setPlayerPosition(cursor);save();
    }catch(err){for(v=started;v>=0;v--){var rows=range(v);for(var j=rows.length-1;j>=0;j--)if(rows[j].start.ticks/T===cue&&rows[j].projectItem.nodeId===items[v].nodeId)rows[j].remove(false,false);s.videoTracks[v].overwriteClip(previous[v],String(first*T));}
        s.setPlayerPosition(cursor);save();throw err;}
    return JSON.stringify({start:cue,endExclusive:end,frames:end-cue,playhead:s.getPlayerPosition().ticks/T});
})()
