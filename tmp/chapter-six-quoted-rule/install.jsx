(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,begin=87094,end=87584;
    var project=File('D:/传送门/剪辑/传送门.prproj'),folder='D:/传送门/剪辑/视频/';
    var backup=File('D:/传送门/tmp/chapter-six-quoted-rule/before.prproj');
    var original=File(folder+'第六节_桌面平动门扫过静止方块.mp4');
    var slow=File(folder+'第六节_平动门缓慢接近静止方块.mp4');
    var files=[File(folder+'第六节_引用时的虚化桌面.mp4'),File(folder+'第六节_原镜头回放_貌似的结论.mp4')];
    if(!s||s.name!=='传送门'||p.path!==project.fsName||Number(s.timebase)!==T||backup.exists)throw Error('工程状态有变');
    var pos=s.getPlayerPosition().ticks,oldClip=null,uses=0;
    for(var q=0;q<p.sequences.numSequences;q++){
        var seq=p.sequences[q];
        for(var v=0;v<seq.videoTracks.numTracks;v++){
            var tr=seq.videoTracks[v];
            for(var j=0;j<tr.clips.numItems;j++){
                var c=tr.clips[j],a=c.start.ticks/T,b=c.end.ticks/T;
                if(seq.sequenceID===s.sequenceID&&a<end&&b>begin&&v<=1)throw Error('引用区间已有画面');
                if(!c.projectItem||c.projectItem.getMediaPath()!==original.fsName)continue;
                uses++;
                if(seq.sequenceID===s.sequenceID&&v===0&&a===86777&&b===begin&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===317)oldClip=c;
            }
        }
    }
    if(uses!==1||!oldClip||!slow.exists||!oldClip.projectItem.canChangeMediaPath())throw Error('前一镜素材或剪辑点有变');
    function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
    function clock(frame){var t=new Time();t.ticks=String(frame*T);return t;}
    function component(clip,id){
        for(var i=0;i<clip.components.numItems;i++)if(clip.components[i].matchName===id)return clip.components[i];
        throw Error('缺少效果 '+id);
    }
    function clipAt(track,frame){
        var clips=s.videoTracks[track].clips;
        for(var i=0;i<clips.numItems;i++)if(clips[i].start.ticks/T===frame)return clips[i];
        throw Error('找不到前文参考镜头 '+frame);
    }
    function copyKey(dst,key,source,oldKey){
        var t=clock(key),value=source.getValueAtTime(clock(oldKey));
        dst.addKey(t);dst.setValueAtKey(t,value,false);
        if(Math.abs(dst.getValueAtTime(t)-value)>.02)throw Error('关键帧未复制 '+key);
    }
    function basename(f){return decodeURI(f.name);}
    function asset(f){
        if(!f.exists)throw Error('缺少素材 '+f.fsName);
        var matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
        if(!matches.length){p.importFiles([f.fsName],true,p.rootItem,false);matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
        if(matches.length!==1||matches[0].getOutPoint(1).ticks/T!==end-begin)throw Error('引用素材时长有变');
        return matches[0];
    }
    save();if(!project.copy(backup.fsName))throw Error('备份失败');
    var it=oldClip.projectItem,oldName=oldClip.name,oldItemName=it.name,placed=[],relinked=false;
    try{
        var items=[asset(files[0]),asset(files[1])];
        it.changeMediaPath(slow.fsName,true);relinked=true;
        if(it.getMediaPath()!==slow.fsName||it.getOutPoint(1).ticks/T!==317)throw Error('前一镜重连异常');
        it.name=basename(slow);if(oldName===basename(original))oldClip.name=basename(slow);
        for(var i=0;i<2;i++){
            var tr=s.videoTracks[i],found=null;
            tr.overwriteClip(items[i],String(begin*T));
            for(var j=0;j<tr.clips.numItems;j++){
                var c=tr.clips[j];if(c.start.ticks/T===begin&&c.projectItem.nodeId===items[i].nodeId)found=c;
            }
            if(!found)throw Error('未找到新镜头');placed.push(found);
            if(found.end.ticks/T!==end||Number(found.inPoint.ticks)!==0)throw Error('引用区间不符');
        }
        var front=placed[1],opacity=component(front,'AE.ADBE Opacity').properties[0],motion=component(front,'AE.ADBE Motion');
        var refFront=clipAt(1,63487),refMotion=component(refFront,'AE.ADBE Motion'),refAlpha=component(refFront,'AE.ADBE Opacity').properties[0];
        var refBlur=component(clipAt(0,62445),'AE.ADBE Gaussian Blur 2');
        var center=refMotion.properties[0].getValue(),scale=refMotion.properties[1].getValue()*866/1080;
        motion.properties[1].setValue(scale,true);motion.properties[0].setValue(center,true);
        var keys=refAlpha.getKeys();
        opacity.setTimeVarying(true);
        for(var i=0;i<keys.length;i++){
            var f=keys[i].ticks/T;copyKey(opacity,f<=32?f:f+121,refAlpha,f);
        }
        app.enableQE();
        var qt=qe.project.getActiveSequence().getVideoTrackAt(0),bgQE=null;
        for(var j=0;j<qt.numItems;j++){
            var c=qt.getItemAt(j);
            if(c&&c.start&&c.start.ticks/T===begin&&c.end.ticks/T===end)bgQE=c;
        }
        var effect=qe.project.getVideoEffectByName(refBlur.displayName);
        if(!bgQE||!effect)throw Error('高斯模糊不可用');
        bgQE.addVideoEffect(effect);
        var fx=component(placed[0],'AE.ADBE Gaussian Blur 2'),blur=fx.properties[0],oldBlur=refBlur.properties[0];
        for(var j=1;j<=2;j++)fx.properties[j].setValue(refBlur.properties[j].getValue(),true);
        blur.setTimeVarying(true);
        keys=oldBlur.getKeys();
        for(var i=0;i<keys.length;i++){
            var f=keys[i].ticks/T;
            if(f>=1042&&f<=1084)copyKey(blur,f-1042,oldBlur,f);
            if(f>=1362)copyKey(blur,f-1410+489,oldBlur,f);
        }
        if(Math.abs(blur.getValueAtTime(clock(200))-42)>.01||Math.abs(opacity.getValueAtTime(clock(134))-100)>.01||Math.abs(motion.properties[1].getValue()-scale)>.01)throw Error('前景或背景参数不符');
        s.setPlayerPosition(pos);save();
    }catch(e){
        for(var i=placed.length-1;i>=0;i--)placed[i].remove(false,false);
        if(relinked){it.changeMediaPath(original.fsName,true);it.name=oldItemName;oldClip.name=oldName;}
        s.setPlayerPosition(pos);save();throw e;
    }
    return 'Installed slowed approach and layered replay, frames '+begin+' to '+end;
})();
