(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,base='D:/传送门/剪辑/视频/';
    var project=File('D:/传送门/剪辑/传送门.prproj'),backup=File('D:/传送门/tmp/chapter-five-embedding-alternative/before.prproj');
    var previous=File(base+'第五节_双门平视与四圈解缠绕.mp4');
    var edits=[[69855, 70055, "第五节_桌面推入与两种嵌入构造打叉.mp4"], [70055, 70385, "第五节_周期双门与问号.mp4"], [70385, 70780, "第五节_双门周期运动与绕转.mp4"], [70780, 71188, "第五节_抛开嵌入与双门持续运动.mp4"]];
    if(!p||p.path!==project.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('工程不符');
    var tr=s.videoTracks[0],joined=false,pos=s.getPlayerPosition().ticks;
    for(var j=0;j<tr.clips.numItems;j++){
        var c=tr.clips[j],a=c.start.ticks/T,b=c.end.ticks/T;
        if(a===69048&&b===69855&&c.projectItem.getMediaPath()===previous.fsName)joined=true;
        if(a<71188&&b>69855)throw Error('目标区间有画面');
    }
    if(!joined||backup.exists)throw Error('前一镜或备份状态有变');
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
        s.setPlayerPosition(pos/T>=69855&&pos/T<71188?pos:String(69855*T));save();
    }catch(err){
        for(var j=placed.length-1;j>=0;j--)placed[j].remove(false,false);
        s.setPlayerPosition(pos);save();throw err;
    }
    return 'INSTALLED '+placed.length+' '+placed[0].start.ticks/T+' '+placed[placed.length-1].end.ticks/T;
})();
