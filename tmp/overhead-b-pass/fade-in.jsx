(function(){
    var project=app.project, seq=project.activeSequence, ticks=Number(seq.timebase);
    if(project.path!==File('D:/传送门/剪辑/传送门.prproj').fsName || seq.name!=='传送门' || ticks!==4233600000)throw Error('工程或序列不符');
    var file=File('D:/传送门/剪辑/视频/第四节_B门经过_横向俯视定格_弱反光.png'), clips=seq.videoTracks[0].clips, clip=null;
    for(var i=0;i<clips.numItems;i++){
        var c=clips[i];
        if(c.start.ticks/ticks===44715 && c.end.ticks/ticks===45509 && c.projectItem.getMediaPath()===file.fsName)clip=c;
    }
    if(!clip)throw Error('未定位俯视定格');
    var opacity=null;
    for(var i=0;i<clip.components.numItems;i++){
        if(clip.components[i].matchName==='AE.ADBE Opacity')opacity=clip.components[i].properties[0];
    }
    if(!opacity)throw Error('未定位不透明度');
    var oldKeys=opacity.getKeys();
    if(oldKeys && oldKeys.length)throw Error('片段已有不透明度关键帧');
    function at(frame){var t=new Time();t.ticks=String(Number(clip.inPoint.ticks)+frame*ticks);return t;}
    var full=opacity.getValueAtTime(at(24)), wasAnimated=opacity.isTimeVarying();
    opacity.setTimeVarying(true);
    try{
        var start=at(0), finish=at(24);
        opacity.addKey(start);opacity.setValueAtKey(start,0,false);
        opacity.addKey(finish);opacity.setValueAtKey(finish,full,true);
        var mid=opacity.getValueAtTime(at(12));
        if(Math.abs(mid-full/2)>1 || Math.abs(opacity.getValueAtTime(at(300))-full)>.1)throw Error('不透明度校验失败 '+mid);
        var ok=project.save();if(ok!==true && ok!==0)throw Error('工程保存失败');
        return [0,mid,full].join(' / ');
    }catch(err){
        opacity.removeKey(start);opacity.removeKey(finish);opacity.setTimeVarying(wasAnimated);
        if(!wasAnimated)opacity.setValue(full,true);
        throw err;
    }
})();
