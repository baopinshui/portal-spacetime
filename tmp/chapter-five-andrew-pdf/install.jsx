(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,begin=62445,end=62840;
    var project=File('D:/传送门/剪辑/传送门.prproj'),backup=File('D:/传送门/tmp/chapter-five-andrew-pdf/before.prproj');
    var bg=File('D:/传送门/剪辑/视频/第五节_静止双门与定域网格缓绕.mp4');
    var file=File('D:/传送门/剪辑/视频/第五节_andrewglez原文_插值度规缓滚.mp4');
    if(!s||p.path!==project.fsName||s.name!=='传送门'||Number(s.timebase)!==T||!file.exists||backup.exists)throw Error('工程或素材状态不符');
    function tm(frame){var a=new Time();a.ticks=String(frame*T);return a;}
    function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
    var v1=s.videoTracks[0].clips,tr=s.videoTracks[1],matched=false;
    for(var i=0;i<v1.numItems;i++){
        var c=v1[i];if(c.start.ticks/T===begin&&c.end.ticks/T===63856&&c.projectItem.getMediaPath()===bg.fsName)matched=true;
    }
    if(!matched)throw Error('底片不符');
    for(var i=0;i<tr.clips.numItems;i++){
        var c=tr.clips[i];if(c.start.ticks/T<end&&c.end.ticks/T>begin)throw Error('V2已有素材');
    }
    save();if(!project.copy(backup.fsName))throw Error('备份失败');
    var items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
    if(!items.length){p.importFiles([file.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
    if(items.length!==1||items[0].getOutPoint(1).ticks/T!==end-begin)throw Error('框内素材长度不符');
    var clip=null,pos=s.getPlayerPosition().ticks;
    try{
        tr.overwriteClip(items[0],String(begin*T));
        for(var i=0;i<tr.clips.numItems;i++){
            var c=tr.clips[i];if(c.start.ticks/T===begin&&c.projectItem.nodeId===items[0].nodeId)clip=c;
        }
        if(!clip||clip.end.ticks/T!==end||clip.inPoint.ticks/T!==0||clip.outPoint.ticks/T!==end-begin)throw Error('V2剪辑点不符');
        var opacity=null,motion=null;
        for(var j=0;j<clip.components.numItems;j++){
            var c=clip.components[j];
            if(c.matchName==='AE.ADBE Opacity')opacity=c.properties[0];
            if(c.matchName==='AE.ADBE Motion')motion=c;
        }
        if(!opacity||!motion)throw Error('缺失运动或不透明度');
        var center=motion.properties[0].getValue();
        if(Math.abs(center[0]-.5)>.0001||Math.abs(center[1]-.5)>.0001)throw Error('位置未居中');
        motion.properties[1].setValue(100,true);
        var keys=[[0,0],[6,7],[26,93],[32,100],[352,100],[359,94],[387,6],[394,0]];
        opacity.setTimeVarying(true);
        for(var j=0;j<keys.length;j++){
            var t=tm(keys[j][0]);opacity.addKey(t);opacity.setValueAtKey(t,keys[j][1],j===keys.length-1);
        }
        var where=Number(pos)/T;
        s.setPlayerPosition(where>=begin+32&&where<end-42?pos:String((begin+198)*T));
        save();return 'INSTALLED '+clip.start.ticks/T+' '+clip.end.ticks/T+' playhead '+s.getPlayerPosition().ticks/T;
    }catch(err){if(clip)clip.remove(false,false);s.setPlayerPosition(pos);save();throw err;}
})();
