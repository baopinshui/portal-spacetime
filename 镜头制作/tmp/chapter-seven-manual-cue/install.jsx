(function () {
    var p=app.project,s=p.activeSequence,T=4233600000;
    var root='D:/传送门/', project=File(root+'剪辑/传送门.prproj'), media=root+'剪辑/视频/';
    var backup=File(root+'tmp/chapter-seven-manual-cue/preinstall.prproj');
    var bounds=[107400,107826,107910,107957,108060,108297];
    var targets=[107400,108113,108197,108244,108347,108584];
    var oldNames=['第六节_回望双门至俯冲中途','第七节_俯冲接近断面','第七节_切入与升格','第七节_断面标题近景','第七节_飞远后回望门面'];
    var newNames=['第六节_环绕延长与原机位起冲','第七节_原俯冲通过句末中点','第七节_原俯冲切入与升格'];
    if (!s||p.path!==project.fsName||s.name!=='传送门'||Number(s.timebase)!==T||backup.exists)throw Error('工程或备份状态有变');
    var track=s.videoTracks[0],pos=s.getPlayerPosition().ticks,old=[],fresh=[],selected=[];
    function at(f){for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];if(Number(c.start.ticks)===f*T)return c;}return null;}
    function count(){
        var n=0;for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];if(c.end.ticks/T>bounds[0]&&c.start.ticks/T<targets[5])n++;}return n;
    }
    function verify(c,start,end,item){
        if(!c||c.projectItem.nodeId!==item.nodeId||c.start.ticks/T!==start||c.end.ticks/T!==end||c.getSpeed()!==1||c.isSpeedReversed()||
            c.inPoint.ticks/T!==0||c.outPoint.ticks/T!==end-start)throw Error('剪点有变 '+start);
    }
    function save(){var n=p.save();if(n!==true&&n!==0)throw Error('保存未完成');}
    if(count()!==5)throw Error('延长区间已有其它素材');
    for(var j=0;j<5;j++){
        var c=at(bounds[j]),expected=File(media+oldNames[j]+'.mp4');
        if(!c||c.projectItem.getMediaPath()!==expected.fsName)throw Error('当前镜头已变 '+bounds[j]);
        old.push(c.projectItem);selected.push(c.isSelected());verify(c,bounds[j],bounds[j+1],old[j]);
    }
    save();if(!project.copy(backup.fsName))throw Error('备份失败');
    for(j=0;j<newNames.length;j++){
        var f=File(media+newNames[j]+'.mp4'),items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
        if(!f.exists)throw Error('缺少成片 '+newNames[j]);
        if(!items.length){p.importFiles([f.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
        if(items.length!==1||Number(items[0].getInPoint(1).ticks)!==0||items[0].getOutPoint(1).ticks/T!==targets[j+1]-targets[j])throw Error('成片时长有误');
        fresh.push(items[0]);
    }
    try {
        var delta=new Time();delta.ticks=String(287*T);
        for(j=4;j>=1;j--){at(bounds[j]).move(delta);verify(at(targets[j]),targets[j],targets[j+1],old[j]);}
        for(j=0;j<3;j++){
            track.overwriteClip(fresh[j],String(targets[j]*T));c=at(targets[j]);
            verify(c,targets[j],targets[j+1],fresh[j]);
            if(selected[j])c.setSelected(true,false);
        }
        if(count()!==5)throw Error('安装后出现意外剪点');
        s.setPlayerPosition(String(108142*T));save();
    } catch(err) {
        for(j=track.clips.numItems-1;j>=0;j--){
            c=track.clips[j];if(c.start.ticks/T<bounds[0]||c.start.ticks/T>=targets[5])continue;
            var owned=false;
            for(var h=0;h<old.length;h++)if(c.projectItem.nodeId===old[h].nodeId)owned=true;
            for(h=0;h<fresh.length;h++)if(c.projectItem.nodeId===fresh[h].nodeId)owned=true;
            if(owned)c.remove(false,false);
        }
        for(j=0;j<5;j++){track.overwriteClip(old[j],String(bounds[j]*T));verify(at(bounds[j]),bounds[j],bounds[j+1],old[j]);}
        s.setPlayerPosition(pos);save();throw err;
    }
    return 'Installed original dive with cue 108142; player at cue.';
})();
