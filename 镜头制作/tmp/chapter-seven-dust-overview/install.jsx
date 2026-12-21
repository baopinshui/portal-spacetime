(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,begin=111663,end=112166;
    var root='D:/传送门/',dir=root+'tmp/chapter-seven-dust-overview/',project=File(root+'剪辑/传送门.prproj');
    var backup=File(dir+'before.prproj'),names=['第七节_滚转尘埃出射延续背景.mp4','第七节_翻转尘埃双门全景回放_无雾.mp4'];
    if(p.path!==project.fsName||!s||s.name!=='传送门'||s.timebase/T!==1)throw Error('工程或序列有变');
    function at(v,f){var cs=s.videoTracks[v].clips;for(var i=0;i<cs.numItems;i++)if(cs[i].start.ticks/T===f)return cs[i];return null;}
    function fx(c,name){for(var i=0;i<c.components.numItems;i++)if(c.components[i].matchName===name)return c.components[i];throw Error('找不到 '+name);}
    function time(f){var t=new Time();t.ticks=String(f*T);return t;}
    function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
    function curve(dst,src){
        var kk=src.getKeys();if(!kk||!kk.length)throw Error('缺少参考关键帧');dst.setTimeVarying(true);
        for(var i=0;i<kk.length;i++){
            var a=kk[i].ticks/T,b=time(a>200?a+13:a),v=src.getValueAtTime(kk[i]);
            dst.addKey(b);dst.setValueAtKey(b,v,false);
            if(Math.abs(dst.getValueAtTime(b)-v)>.02)throw Error('关键帧校验失败');
        }
    }
    var prev=at(0,111217);
    if(!prev||prev.end.ticks/T!==begin||prev.name.indexOf('滚转门尘埃螺旋出射')<0)throw Error('前一镜剪辑点有变');
    for(var j=0;j<s.videoTracks.numTracks;j++){
        var tr=s.videoTracks[j],cs=tr.clips;
        for(var i=0;i<cs.numItems;i++)if(cs[i].start.ticks/T<end&&cs[i].end.ticks/T>begin)throw Error('目标区间已有画面 '+j);
    }
    var ref=fx(at(0,87094),'AE.ADBE Gaussian Blur 2'),alphaRef=fx(at(1,87094),'AE.ADBE Opacity').properties[0];
    var files=[],items=[],placed=[],pos=s.getPlayerPosition().ticks;
    for(i=0;i<names.length;i++){
        var f=File(root+'剪辑/视频/'+names[i]);if(!f.exists)throw Error('缺少素材 '+names[i]);files.push(f);
    }
    save();if(!backup.exists&&!project.copy(backup.fsName))throw Error('备份失败');
    for(i=0;i<files.length;i++){
        var a=p.rootItem.findItemsMatchingMediaPath(files[i].fsName,1);
        if(!a.length){p.importFiles([files[i].fsName],true,p.rootItem,false);a=p.rootItem.findItemsMatchingMediaPath(files[i].fsName,1);}
        if(a.length!==1||a[0].getInPoint(1).ticks/T!==0||a[0].getOutPoint(1).ticks/T!==end-begin)throw Error('素材帧数不符 '+names[i]);
        items.push(a[0]);
    }
    try{
        for(i=0;i<items.length;i++){
            s.videoTracks[i].overwriteClip(items[i],String(begin*T));
            var c=at(i,begin);if(!c||c.projectItem.nodeId!==items[i].nodeId)throw Error('剪辑插入失败 '+i);
            placed.push(c);if(c.end.ticks/T!==end)throw Error('剪辑边界错误');
        }
        app.enableQE();var qt=qe.project.getActiveSequence().getVideoTrackAt(0),target=null;
        for(i=0;i<qt.numItems;i++){var q=qt.getItemAt(i);if(q&&q.start&&q.start.ticks/T===begin&&q.end.ticks/T===end)target=q;}
        var effect=qe.project.getVideoEffectByName(ref.displayName);if(!target||!effect)throw Error('无法添加高斯模糊');
        target.addVideoEffect(effect);
        var blur=fx(placed[0],'AE.ADBE Gaussian Blur 2').properties;
        for(i=1;i<=2;i++)blur[i].setValue(ref.properties[i].getValue(),false);
        curve(blur[0],ref.properties[0]);
        var motion=fx(placed[1],'AE.ADBE Motion').properties;
        motion[0].setValue([.5,.5],false);motion[1].setValue(100,false);
        var opacity=fx(placed[1],'AE.ADBE Opacity').properties[0];curve(opacity,alphaRef);
        if(Math.abs(blur[0].getValueAtTime(time(150))-42)>.01||opacity.getValueAtTime(time(150))<99.99)throw Error('虚化参数不符');
        s.setPlayerPosition(pos);save();
    }catch(e){
        for(i=placed.length-1;i>=0;i--)placed[i].remove(false,false);
        s.setPlayerPosition(pos);save();throw e;
    }
    return 'V1+V2 '+begin+'..'+end+' / 503';
})()
