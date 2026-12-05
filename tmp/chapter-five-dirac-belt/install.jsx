(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,base='D:/传送门/剪辑/视频/';
    var project=File('D:/传送门/剪辑/传送门.prproj'),backup=File('D:/传送门/tmp/chapter-five-dirac-belt/before.prproj');
    var previous=File(base+'第五节_分屏退回桌面嵌入全景.mp4');
    var edits=[[68123,68822,"第五节_狄拉克纽带与方块两圈复原.mp4"]];
    if(!p||p.path!==project.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('工程不符');
    var paperClip=null,paperChanged=false,tr=s.videoTracks[0],joined=false,pos=s.getPlayerPosition().ticks;
    for(var j=0;j<tr.clips.numItems;j++){
        var c=tr.clips[j],a=c.start.ticks/T,b=c.end.ticks/T;
        if(a===67871&&b===68123&&c.projectItem.getMediaPath()===previous.fsName){joined=true;paperClip=c;}
        if(a<68822&&b>68123)throw Error('目标区间有画面');
    }
    if(!joined||backup.exists)throw Error('前一镜或备份状态有变');
    var fresh=File(base+'第五节_分屏退回桌面嵌入全景_纸面淡出.mp4'),used=0;
    if(!fresh.exists||!paperClip.projectItem.canChangeMediaPath()||Number(paperClip.inPoint.ticks)!==0||Number(paperClip.outPoint.ticks)/T!==252)throw Error('纸面素材状态有变');
    for(var n=0;n<p.sequences.numSequences;n++)for(var v=0;v<p.sequences[n].videoTracks.numTracks;v++){
        var cls=p.sequences[n].videoTracks[v].clips;
        for(var j=0;j<cls.numItems;j++)if(cls[j].projectItem&&cls[j].projectItem.getMediaPath()===previous.fsName)used++;
    }
    if(used!==1)throw Error('纸面镜头有其他引用');
    function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
    save();if(!project.copy(backup.fsName))throw Error('备份失败');
    var assets=[],placed=[];
    for(var j=0;j<edits.length;j++){
        var e=edits[j],f=File(base+e[2]);
        if(!f.exists)throw Error('素材缺失 '+e[2]);
        var matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
        if(!matches.length){p.importFiles([f.fsName],true,p.rootItem,false);matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
        if(matches.length!==1||matches[0].getOutPoint(1).ticks/T!==e[1]-e[0])throw Error('素材帧数不符 '+e[2]);
        assets.push(matches[0]);
    }
    try{
        paperClip.projectItem.changeMediaPath(fresh.fsName,true);
        paperChanged=paperClip.projectItem.getMediaPath()===fresh.fsName;
        if(!paperChanged||paperClip.projectItem.getOutPoint(1).ticks/T!==252)throw Error('纸面重连失败');
        for(var j=0;j<edits.length;j++){
            var e=edits[j],added=null;
            tr.overwriteClip(assets[j],String(e[0]*T));
            for(var i=0;i<tr.clips.numItems;i++){
                var c=tr.clips[i];
                if(c.start.ticks/T===e[0]&&c.projectItem.nodeId===assets[j].nodeId)added=c;
            }
            if(!added)throw Error('无法核对剪辑 '+e[2]);placed.push(added);
            if(added.end.ticks/T!==e[1]||added.inPoint.ticks/T!==0||added.outPoint.ticks/T!==e[1]-e[0])throw Error('剪辑点不符 '+e[2]);
        }
        s.setPlayerPosition(pos/T>=68166&&pos/T<68822?pos:String(68181*T));save();
    }catch(err){
        if(paperChanged)paperClip.projectItem.changeMediaPath(previous.fsName,true);
        for(var j=placed.length-1;j>=0;j--)placed[j].remove(false,false);
        s.setPlayerPosition(pos);save();throw err;
    }
    return 'INSTALLED '+placed.length+' '+placed[0].start.ticks/T+' '+placed[placed.length-1].end.ticks/T;
})();
