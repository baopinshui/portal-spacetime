(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,start=62154,join=62445,end=63856;
    var project=File('D:/传送门/剪辑/传送门.prproj'),backup=File('D:/传送门/tmp/chapter-five-grid-orbit/before.prproj');
    var base='D:/传送门/剪辑/视频/';
    var old=File(base+'第五节_门回到桌面中央与定域网格.mp4');
    var first=File(base+'第五节_门回到桌面中央与定域网格_线框明暗修正.mp4');
    var orbit=File(base+'第五节_静止双门与定域网格缓绕.mp4');
    if(!s||s.name!=='传送门'||p.path!==project.fsName||Number(s.timebase)!==T||!first.exists||!orbit.exists||backup.exists)throw Error('工程或素材状态不符');
    var v1=s.videoTracks[0],count=0,head=null;
    for(var h=0;h<p.sequences.numSequences;h++){
        var seq=p.sequences[h];
        for(var j=0;j<seq.videoTracks.numTracks;j++){
            var clips=seq.videoTracks[j].clips;
            for(var i=0;i<clips.numItems;i++){
                var c=clips[i];
                if(seq.sequenceID===s.sequenceID && j===0 && Number(c.start.ticks)<end*T && Number(c.end.ticks)>join*T)throw Error('续段范围已占用');
                if(c.projectItem.getMediaPath()!==old.fsName)continue;
                count++;
                if(seq.sequenceID===s.sequenceID && j===0 && Number(c.start.ticks)===start*T && Number(c.end.ticks)===join*T)head=c;
            }
        }
    }
    if(count!==1||!head||Number(head.inPoint.ticks)!==0||Number(head.outPoint.ticks)!==(join-start)*T||!head.projectItem.canChangeMediaPath())throw Error('上一段状态已变');
    function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
    var pos=s.getPlayerPosition().ticks,media=head.projectItem,added=null;
    save();if(!project.copy(backup.fsName))throw Error('备份失败');
    var items=p.rootItem.findItemsMatchingMediaPath(orbit.fsName,1);
    if(!items.length){
        p.importFiles([orbit.fsName],true,p.rootItem,false);
        items=p.rootItem.findItemsMatchingMediaPath(orbit.fsName,1);
    }
    if(items.length!==1||Number(items[0].getOutPoint(1).ticks)!==(end-join)*T)throw Error('续段长度不符');
    try {
        media.changeMediaPath(first.fsName,true);
        if(media.getMediaPath()!==first.fsName||Number(media.getOutPoint(1).ticks)!==(join-start)*T||Number(head.end.ticks)!==join*T)throw Error('上一段重连失败');
        v1.overwriteClip(items[0],String(join*T));
        for(var i=0;i<v1.clips.numItems;i++){
            var c=v1.clips[i];
            if(Number(c.start.ticks)===join*T && c.projectItem.nodeId===items[0].nodeId)added=c;
        }
        if(!added||Number(added.end.ticks)!==end*T||Number(added.inPoint.ticks)!==0||Number(added.outPoint.ticks)!==(end-join)*T)throw Error('续段入出点不符');
        s.setPlayerPosition(Number(pos)>=start*T&&Number(pos)<end*T?pos:String((end-2)*T));
        save();
    } catch(e) {
        if(added)added.remove(false,false);
        if(media.getMediaPath()===first.fsName)media.changeMediaPath(old.fsName,true);
        s.setPlayerPosition(pos);save();throw e;
    }
    return 'INSTALLED '+media.getMediaPath()+' | '+added.projectItem.getMediaPath()+' | '+start+'/'+join+'/'+end+' | playhead '+Number(s.getPlayerPosition().ticks)/T;
})();
