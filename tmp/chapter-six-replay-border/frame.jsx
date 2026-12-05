(function(){
    var p=app.project,s=p.activeSequence,T=4233600000;
    var root='D:/传送门/',work=root+'tmp/chapter-six-replay-border/',assets=root+'剪辑/视频/';
    var project=File(root+'剪辑/传送门.prproj'),backup=File(work+'before.prproj');
    if(!s||s.name!=='传送门'||p.path!==project.fsName||Number(s.timebase)!==T)throw Error('序列不符');
    var foreground=File(assets+'第六节_原镜头回放_貌似的结论.mp4'),png=File(assets+'第六节_回放小窗白边.png');
    var track=s.videoTracks[2],clips=s.videoTracks[1].clips,clip=null;
    for(var i=0;i<clips.numItems;i++){
        var c=clips[i];if(c.projectItem&&c.projectItem.getMediaPath()===foreground.fsName){
            if(clip)throw Error('多个回放片段');clip=c;
        }
    }
    if(!clip||!track)throw Error('找不到回放小窗');
    function effect(c,n){for(var i=0;i<c.components.numItems;i++)if(c.components[i].matchName===n)return c.components[i];throw Error(n);}
    function tm(t){var o=new Time();o.ticks=String(t);return o;}
    var motion=effect(clip,'AE.ADBE Motion').properties,crop=effect(clip,'AE.ADBE AECrop').properties;
    var center=motion[0].getValue(),scale=motion[1].getValue()/100;
    var left=Math.round(1920*(center[0]+scale*(crop[0].getValue()/100-.5)));
    var top=Math.round(1080*(center[1]+scale*(crop[1].getValue()/100-.5)));
    var right=Math.round(1920*(center[0]+scale*(.5-crop[2].getValue()/100)));
    var bottom=Math.round(1080*(center[1]+scale*(.5-crop[3].getValue()/100)));
    if([left,top,right,bottom].join('/')!=='311/107/1609/973')throw Error('小窗边界 '+[left,top,right,bottom]);
    var start=Number(clip.start.ticks),end=Number(clip.end.ticks),pos=s.getPlayerPosition().ticks;
    for(var j=0;j<track.clips.numItems;j++){var c=track.clips[j];if(Number(c.start.ticks)<end&&Number(c.end.ticks)>start)throw Error('白边轨道已占用');}
    function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
    if(!png.exists||backup.exists)throw Error('素材或备份状态有变');
    save();if(!project.copy(backup.fsName))throw Error('未能备份工程');
    var items=p.rootItem.findItemsMatchingMediaPath(png.fsName,1);
    if(!items.length){p.importFiles([png.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(png.fsName,1);}
    if(items.length!==1)throw Error('白边素材缺失');
    var it=items[0],offset=Number(it.getInPoint(1).ticks),placed=null;
    it.setOutPoint(tm(offset+end-start).seconds,1);
    var available=Number(it.getOutPoint(1).ticks)-offset;
    if(Math.abs(available-(end-start))>2*T)throw Error('素材长度不符');
    for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];if(Number(c.start.ticks)<start+available&&Number(c.end.ticks)>start)throw Error('素材尾部与下一剪辑重叠');}
    try{
        track.overwriteClip(it,String(start));
        for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];if(c.start.ticks===clip.start.ticks&&c.projectItem.nodeId===it.nodeId)placed=c;}
        if(!placed)throw Error('白边未放入');
        if(Number(placed.end.ticks)!==end)placed.end=tm(end);
        if(Number(placed.end.ticks)!==end)throw Error('白边结束点不符');
        var src=effect(clip,'AE.ADBE Opacity').properties[0],dst=effect(placed,'AE.ADBE Opacity').properties[0];
        var keys=src.getKeys(),delta=Number(placed.inPoint.ticks)-Number(clip.inPoint.ticks);
        dst.setTimeVarying(true);
        for(var k=0;k<keys.length;k++){var at=tm(Number(keys[k].ticks)+delta);dst.addKey(at);dst.setValueAtKey(at,src.getValueAtTime(keys[k]),false);}
        for(var t=0;t<(end-start)/T;t++){
            var f=Number(clip.inPoint.ticks)+t*T;
            if(Math.abs(src.getValueAtTime(tm(f))-dst.getValueAtTime(tm(f+delta)))>.05)throw Error('淡入淡出不同步 '+t);
        }
        s.setPlayerPosition(pos);save();
    }catch(e){if(placed)placed.remove(false,false);s.setPlayerPosition(pos);save();throw e;}
    return 'Border '+[left,top,right,bottom]+' / '+(end-start)/T+' frames';
})();
