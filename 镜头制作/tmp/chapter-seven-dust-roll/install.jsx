(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,begin=111371,cut=111500,end=111663;
    var root='D:/传送门/',dir=root+'tmp/chapter-seven-dust-roll/',media=root+'剪辑/视频/';
    var previous=File(media+'第七节_A门从右上扫过尘埃共速出射.mp4');
    var files=[File(media+'第七节_翻转尘埃倒带至滚转预位.mp4'),File(media+'第七节_尘埃法向入射滚转门与螺旋出射.mp4')];
    var spans=[[begin,cut],[cut,end]],pr=File(root+'剪辑/传送门.prproj'),backup=File(dir+'before.prproj');
    if(!s||s.name!=='传送门'||p.path!==pr.fsName||Number(s.timebase)!==T||backup.exists)throw Error('工程或序列有变');
    var track=s.videoTracks[0],was=null,at=s.getPlayerPosition().ticks,items=[],placed=[];
    function ticks(n){var t=new Time();t.ticks=String(n*T);return t;}
    function path(c){return c.projectItem?c.projectItem.getMediaPath():'';}
    function save(){var n=p.save();if(n!==0&&n!==true)throw Error('保存失败');}
    for(var v=0;v<s.videoTracks.numTracks;v++){
        var cs=s.videoTracks[v].clips;
        for(var i=0;i<cs.numItems;i++){var c=cs[i],a=c.start.ticks/T,b=c.end.ticks/T;
            if(b<=begin||a>=end)continue;
            if(v===0&&a===110695&&b===111438&&path(c)===previous.fsName&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===743){was=c;continue;}
            throw Error('目标区间已有其他画面 '+c.name);
        }
    }
    if(!was)throw Error('找不到指定的上一镜');
    for(var j=0;j<files.length;j++)if(!files[j].exists)throw Error('素材缺少 '+files[j].name);
    save();if(!pr.copy(backup.fsName))throw Error('备份失败');
    for(var j=0;j<files.length;j++){
        var matches=p.rootItem.findItemsMatchingMediaPath(files[j].fsName,1);
        if(!matches.length){p.importFiles([files[j].fsName],true,p.rootItem,false);matches=p.rootItem.findItemsMatchingMediaPath(files[j].fsName,1);}
        if(matches.length!==1||matches[0].getInPoint(1).ticks/T!==0||matches[0].getOutPoint(1).ticks/T!==spans[j][1]-spans[j][0])throw Error('素材时长有变');
        items.push(matches[0]);
    }
    try{
        was.end=ticks(begin);
        if(was.end.ticks/T!==begin)throw Error('前镜结尾未到指定帧');
        for(var j=0;j<files.length;j++){
            track.overwriteClip(items[j],String(spans[j][0]*T));
            var hit=null;
            for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];if(path(c)===files[j].fsName&&c.start.ticks/T===spans[j][0]){hit=c;break;}}
            if(hit)placed.push(hit);
            if(!hit||hit.end.ticks/T!==spans[j][1]||hit.inPoint.ticks/T!==0)throw Error('剪点异常');
        }
        s.setPlayerPosition(at);save();
    }catch(err){
        for(var j=placed.length-1;j>=0;j--)placed[j].remove(false,false);
        was.end=ticks(111438);s.setPlayerPosition(at);save();throw err;
    }
    return 'V1 '+begin+'..'+cut+'..'+end+', playhead '+s.getPlayerPosition().ticks/T;
})()
