(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,begin=62445,movieIn=63487,end=63856;
    var base='D:/传送门/剪辑/视频/',proj=File('D:/传送门/剪辑/传送门.prproj');
    var backup=File('D:/传送门/tmp/chapter-five-andrew-paper/before.prproj');
    var old=File(base+'第五节_静止双门与定域网格缓绕.mp4'),paper=File(base+'第五节_纸面认同与非惯性门横向压强.mp4');
    var pdf=File(base+'第五节_andrewglez原文_插值度规缓滚.mp4'),movie=File(base+'第五节_andrewglez原始测地线演示_慢放.mp4');
    if(!s||s.name!=='传送门'||p.path!==proj.fsName||Number(s.timebase)!==T||backup.exists||!movie.exists||!paper.exists)throw Error('工程或素材状态不符');
    var target=null,count=0,prior=null,tr=s.videoTracks[1];
    function fx(clip,name){
        for(var i=0;i<clip.components.numItems;i++)if(clip.components[i].matchName===name)return clip.components[i];
        throw Error('效果缺失 '+name);
    }
    for(var h=0;h<p.sequences.numSequences;h++){
        var seq=p.sequences[h];
        for(var j=0;j<seq.videoTracks.numTracks;j++){
            var clips=seq.videoTracks[j].clips;
            for(var i=0;i<clips.numItems;i++){
                var c=clips[i],file=c.projectItem.getMediaPath();
                if(file===old.fsName){count++;if(seq.sequenceID===s.sequenceID&&j===0&&c.start.ticks/T===begin&&c.end.ticks/T===end)target=c;}
                if(seq.sequenceID!==s.sequenceID||j!==1)continue;
                if(file===pdf.fsName&&c.start.ticks/T===begin&&c.end.ticks/T===62840)prior=c;
                if(c.start.ticks/T<end&&c.end.ticks/T>movieIn)throw Error('V2原片位置已占用');
            }
        }
    }
    if(count!==1||!target||!prior||!target.projectItem.canChangeMediaPath()||target.inPoint.ticks/T!==0||target.outPoint.ticks/T!==1411)throw Error('底片或PDF状态有变');
    function time(k){var t=new Time();t.ticks=String(k*T);return t;}
    function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
    var blur=fx(target,'AE.ADBE Gaussian Blur 2').properties[0],orig=blur.getKeys(),planned=[];
    function smooth(u){return u*u*u*(10+u*(-15+6*u));}
    for(var j=0;j<=7;j++)planned.push([353+6*j,42*(1-smooth(j/7))]);
    for(var j=0;j<=7;j++)planned.push([1042+6*j,42*smooth(j/7)]);
    function checkVal(prop,k,value){if(Math.abs(prop.getValueAtTime(time(k))-value)>.03)throw Error('关键帧不符 '+k);}
    checkVal(blur,0,0);checkVal(blur,600,42);checkVal(blur,1362,42);checkVal(blur,1410,0);
    for(var j=0;j<orig.length;j++)for(var k=0;k<planned.length;k++)if(orig[j].ticks/T===planned[k][0])throw Error('新关键帧位置已占用');
    var pos=s.getPlayerPosition().ticks,media=target.projectItem,added=null,insertedKeys=[];
    save();if(!proj.copy(backup.fsName))throw Error('工程备份失败');
    var refs=p.rootItem.findItemsMatchingMediaPath(movie.fsName,1);
    if(!refs.length){p.importFiles([movie.fsName],true,p.rootItem,false);refs=p.rootItem.findItemsMatchingMediaPath(movie.fsName,1);}
    if(refs.length!==1||refs[0].getOutPoint(1).ticks/T!==369)throw Error('原片小窗时长不符');
    try{
        media.changeMediaPath(paper.fsName,true);
        if(media.getMediaPath()!==paper.fsName||media.getOutPoint(1).ticks/T!==1411||target.end.ticks/T!==end)throw Error('底片重连失败');
        for(var k=0;k<planned.length;k++){
            var key=planned[k],at=time(key[0]);blur.addKey(at);insertedKeys.push(at);blur.setValueAtKey(at,key[1],k===planned.length-1);
        }
        checkVal(blur,395,0);checkVal(blur,740,0);checkVal(blur,1042,0);checkVal(blur,1120,42);checkVal(blur,1410,0);
        tr.overwriteClip(refs[0],String(movieIn*T));
        for(var j=0;j<tr.clips.numItems;j++){
            var c=tr.clips[j];if(c.start.ticks/T===movieIn&&c.projectItem.nodeId===refs[0].nodeId)added=c;
        }
        if(!added||added.end.ticks/T!==end||added.inPoint.ticks/T!==0||added.outPoint.ticks/T!==369)throw Error('小窗剪辑点有误');
        var motion=fx(added,'AE.ADBE Motion'),refmotion=fx(prior,'AE.ADBE Motion');
        motion.properties[1].setValue(refmotion.properties[1].getValue(),false);
        var center=motion.properties[0].getValue();
        if(Math.abs(center[0]-.5)>.0001||Math.abs(center[1]-.5)>.0001)throw Error('原片位置未居中');
        var opacity=fx(added,'AE.ADBE Opacity').properties[0],fade=[[0,0],[6,7],[26,93],[32,100],[326,100],[333,94],[361,6],[368,0]];
        opacity.setTimeVarying(true);
        for(var k=0;k<fade.length;k++){var at=time(fade[k][0]);opacity.addKey(at);opacity.setValueAtKey(at,fade[k][1],k===fade.length-1);}
        var where=Number(pos)/T;s.setPlayerPosition(where>=62840&&where<end?pos:String(62840*T));
        save();
    }catch(e){
        if(added)added.remove(false,false);
        for(var j=0;j<insertedKeys.length;j++)blur.removeKey(insertedKeys[j]);
        if(media.getMediaPath()===paper.fsName)media.changeMediaPath(old.fsName,true);
        s.setPlayerPosition(pos);save();throw e;
    }
    return 'INSTALLED V1 '+media.getMediaPath()+' | V2 '+added.start.ticks/T+'–'+added.end.ticks/T+' | playhead '+s.getPlayerPosition().ticks/T;
})();
