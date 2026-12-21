(function(){
    var root='D:/传送门/',p=app.project,s=p.activeSequence,T=4233600000,start=96269,end=96985,trim=start-24;
    var project=File(root+'剪辑/传送门.prproj'),backup=File(root+'tmp/chapter-six-normal-roll/before.prproj');
    var assets=[[0,start,'第六节_A门正面停止翻转与匀速滚转.mp4'],[1,trim,'第六节_滚转门的守恒律化简.mov']];
    function time(frame){var t=new Time();t.ticks=String(frame*T);return t;}
    function save(){var ok=p.save();if(ok!==true&&ok!==0)throw Error('保存失败');}
    function at(tr,begin){var clips=s.videoTracks[tr].clips;for(var i=0;i<clips.numItems;i++)if(clips[i].start.ticks/T===begin)return clips[i];return null;}
    if(!s||s.name!=='传送门'||p.path!==project.fsName||Number(s.timebase)!==T)throw Error('工程不符');
    var ref=at(1,94706),prev=at(0,94706);
    if(!ref||!prev||ref.end.ticks/T!==start||prev.end.ticks/T!==start||
       ref.name!=='第六节_切向动量与有效势守恒.png'||prev.name!=='第六节_两条守恒律下的A门环绕.mp4')throw Error('前镜剪辑点不同');
    for(var j=0;j<s.videoTracks.numTracks;j++){var tr=s.videoTracks[j];for(var i=0;i<tr.clips.numItems;i++){
        var c=tr.clips[i];if(c.start.ticks/T<end&&c.end.ticks/T>start)throw Error('目标已有画面 '+c.name);
    }}
    if(backup.exists)throw Error('备份已存在');
    var pos=s.getPlayerPosition().ticks,items=[],placed=[];
    save();if(!project.copy(backup.fsName))throw Error('备份失败');
    for(i=0;i<assets.length;i++){
        var a=assets[i],f=File(root+'剪辑/视频/'+a[2]);if(!f.exists)throw Error('未找到 '+a[2]);
        var matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
        if(!matches.length){p.importFiles([f.fsName],true,p.rootItem,false);matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
        if(matches.length!==1)throw Error('导入 '+a[2]);var item=matches[0];
        if((Number(item.getOutPoint(1).ticks)-Number(item.getInPoint(1).ticks))/T!==end-a[1])throw Error('时长 '+a[2]);
        items.push(item);
    }
    try{
        ref.end=time(trim);if(ref.end.ticks/T!==trim)throw Error('前段出点');
        for(i=0;i<assets.length;i++){
            a=assets[i];s.videoTracks[a[0]].overwriteClip(items[i],String(a[1]*T));
            var clip=at(a[0],a[1]);if(!clip||clip.projectItem.nodeId!==items[i].nodeId)throw Error('插入 '+a[2]);
            placed.push(clip);if(clip.end.ticks/T!==end)throw Error('末帧');
        }
        s.setPlayerPosition(pos);save();
    }catch(err){
        for(i=placed.length-1;i>=0;i--)placed[i].remove(false,false);
        ref.end=time(start);s.setPlayerPosition(pos);save();throw err;
    }
    return 'Installed '+trim+' '+start+' '+end;
})();
