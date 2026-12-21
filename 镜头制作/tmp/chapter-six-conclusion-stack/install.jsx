(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,begin=92961,end=94255;
    var root='D:/传送门/',project=File(root+'剪辑/传送门.prproj'),backup=File(root+'tmp/chapter-six-conclusion-stack/before.prproj');
    var specs=[
        [0,92961,'第六节_右屏展开与静态环绕A门.mp4'],
        [1,93317,'第六节_惯性门扫物体的原结论回放.mp4'],
        [2,93669,'第六节_相对转轴速度的猜想回顾.png'],
        [3,93806,'第六节_相对圆心动量的猜想回顾.png'],
        [4,93938,'第六节_非惯性门回顾红叉.png']
    ];
    if(!s||s.name!=='传送门'||p.path!==project.fsName||Number(s.timebase)!==T||s.videoTracks.numTracks<5)throw Error('工程不符');
    function at(track,frame){var t=s.videoTracks[track];for(var j=0;j<t.clips.numItems;j++)if(t.clips[j].start.ticks/T===frame)return t.clips[j];return null;}
    function fx(clip,name){for(var j=0;j<clip.components.numItems;j++){var v=clip.components[j];if(v.matchName===name)return v;}throw Error('Effect '+name);}
    function time(ticks){var o=new Time();o.ticks=String(ticks);return o;}
    function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
    function bin(file){
        var a=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
        if(!a.length){p.importFiles([file.fsName],true,p.rootItem,false);a=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
        if(a.length!==1)throw Error('素材缺失 '+file.name);return a[0];
    }
    var prev=at(0,92432);
    if(!prev||Number(prev.end.ticks)/T!==begin||prev.projectItem.getMediaPath()!==File(root+'剪辑/视频/第六节_右侧回望远去的A门.mp4').fsName)throw Error('前一段已改动');
    for(var i=0;i<s.videoTracks.numTracks;i++){
        var track=s.videoTracks[i];
        for(var j=0;j<track.clips.numItems;j++){
            var c=track.clips[j];if(c.start.ticks/T<end&&c.end.ticks/T>begin)throw Error('目标区间有画面');
        }
    }
    var refBG=at(0,87094),refFG=at(1,87094);
    var referenceBlur=fx(refBG,'AE.ADBE Gaussian Blur 2'),referenceOpacity=fx(refFG,'AE.ADBE Opacity').properties[0];
    var items=[],clips=[],pos=s.getPlayerPosition().ticks;
    if(backup.exists)throw Error('该工作目录已安装过');
    save();if(!project.copy(backup.fsName))throw Error('备份失败');
    for(i=0;i<specs.length;i++){
        var spec=specs[i],file=File(root+'剪辑/视频/'+spec[2]);
        if(!file.exists)throw Error('素材不存在 '+spec[2]);var item=bin(file);
        var wanted=end-spec[1],offset=Number(item.getInPoint(1).ticks);
        if(i>=2)item.setOutPoint(time(offset+wanted*T).seconds,1);
        if(Math.abs((Number(item.getOutPoint(1).ticks)-offset)/T-wanted)>(i>=2?1:.001))throw Error('素材时长 '+spec[2]);
        items.push(item);
    }
    function key(clip,prop,frame,value){
        var t=time(Number(clip.inPoint.ticks)+(frame-clip.start.ticks/T)*T);
        if(!prop.isTimeVarying())prop.setTimeVarying(true);
        prop.addKey(t);prop.setValueAtKey(t,value,false);
    }
    function pose(clip,frame,v){
        var m=fx(clip,'AE.ADBE Motion').properties;
        key(clip,m[0],frame,[v[0]/1920,v[1]/1080]);key(clip,m[1],frame,v[2]);key(clip,m[4],frame,v[3]);
    }
    function animate(clip,keys){
        pose(clip,keys[0][0],keys[0].slice(1));
        for(var i=1;i<keys.length;i++){
            var a=keys[i-1],b=keys[i],moved=false;
            for(var j=1;j<=4;j++)if(a[j]!==b[j])moved=true;
            if(moved)for(var n=a[0]+7;n<b[0];n+=7){
                var u=(n-a[0])/(b[0]-a[0]);u=u*u*u*(10+u*(-15+6*u));var v=[];
                for(var j=1;j<=4;j++)v.push(a[j]+(b[j]-a[j])*u);
                pose(clip,n,v);
            }
            pose(clip,b[0],b.slice(1));
        }
    }
    function alpha(clip,keys){
        var a=fx(clip,'AE.ADBE Opacity').properties[0];
        for(var i=0;i<keys.length;i++)key(clip,a,keys[i][0],keys[i][1]);
    }
    try{
        for(i=0;i<specs.length;i++){
            var e=specs[i],tr=s.videoTracks[e[0]];
            tr.overwriteClip(items[i],String(e[1]*T));
            var added=at(e[0],e[1]);if(!added||added.projectItem.nodeId!==items[i].nodeId)throw Error('插入失败 '+i);
            clips.push(added);if(Number(added.end.ticks)!==end*T)added.end=time(end*T);
            if(added.end.ticks/T!==end)throw Error('结束点 '+i);
        }
        app.enableQE();var qt=qe.project.getActiveSequence().getVideoTrackAt(0),qb=null;
        for(i=0;i<qt.numItems;i++){var q=qt.getItemAt(i);if(q&&q.start&&q.start.ticks/T===begin&&q.end.ticks/T===end)qb=q;}
        var gaussian=qe.project.getVideoEffectByName(referenceBlur.displayName);
        if(!qb||!gaussian)throw Error('无法添加参考镜头的高斯模糊');qb.addVideoEffect(gaussian);
        var blur=fx(clips[0],'AE.ADBE Gaussian Blur 2').properties, ref=referenceBlur.properties;
        blur[1].setValue(ref[1].getValue(),false);blur[2].setValue(ref[2].getValue(),false);
        key(clips[0],blur[0],begin,0);
        for(i=0;i<=42;i+=3)key(clips[0],blur[0],93317+i,ref[0].getValueAtTime(time(Number(refBG.inPoint.ticks)+i*T)));
        var al=fx(clips[1],'AE.ADBE Opacity').properties[0];
        for(i=0;i<=32;i+=2)key(clips[1],al,93317+i,referenceOpacity.getValueAtTime(time(Number(refFG.inPoint.ticks)+i*T)));
        animate(clips[1],[[93317,960,540,100,0],[93660,960,540,100,0],[93737,680,405,76,-7],
                          [93806,680,405,76,-7],[93869,612,388,70,-8]]);
        animate(clips[2],[[93669,1022,504,87,-3.5],[93722,1070,485,84,3],
                          [93806,1070,485,84,3],[93871,1280,379,69,7.5]]);
        alpha(clips[2],[[93669,0],[93673,6],[93689,94],[93693,100]]);
        animate(clips[3],[[93806,959,585,70,4.5],[93860,1001,624,66,-3.5]]);
        alpha(clips[3],[[93806,0],[93810,6],[93826,94],[93830,100]]);
        animate(clips[4],[[93938,968,507,90,0],[93949,968,507,103,0],[93959,968,507,100,0]]);
        alpha(clips[4],[[93938,0],[93942,35],[93948,100]]);
        s.setPlayerPosition(pos);save();
    }catch(err){for(i=clips.length-1;i>=0;i--)clips[i].remove(false,false);s.setPlayerPosition(pos);save();throw err;}
    return 'Installed native orbit, Gaussian blur, three cards and the cross '+begin+' '+end;
})();
