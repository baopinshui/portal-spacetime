(function(){
    var p=app.project,s=p.activeSequence,T=4233600000;
    var project=File('D:/传送门/剪辑/传送门.prproj');
    var source=File('D:/传送门/剪辑/视频/第五节_静止双门与定域网格缓绕.mp4');
    var backup=File('D:/传送门/tmp/chapter-five-orbit-blur/before.prproj');
    if(p.path!==project.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||backup.exists)throw Error('工程或备份状态不符');
    app.enableQE();
    var tr=s.videoTracks[0],qtr=qe.project.getActiveSequence().getVideoTrackAt(0),clip=null,qc=null;
    for(var i=0;i<tr.clips.numItems;i++){
        var c=tr.clips[i];if(c.start.ticks/T===62445&&c.end.ticks/T===63856&&c.projectItem.getMediaPath()===source.fsName)clip=c;
    }
    for(var i=0;i<qtr.numItems;i++){
        var c=qtr.getItemAt(i);if(c&&c.start&&c.start.ticks/T===62445&&c.end.ticks/T===63856&&c.name===clip.name)qc=c;
    }
    var effect=qe.project.getVideoEffectByName('高斯模糊');
    if(!clip||!qc||!effect||effect.name!=='高斯模糊'||clip.components.numItems!==2)throw Error('目标素材或效果不符');
    var result=p.save();
    if((result!==true&&result!==0)||!project.copy(backup.fsName))throw Error('备份失败');
    qc.addVideoEffect(effect);
    var out=[];
    for(var k=2;k<clip.components.numItems;k++){
        var comp=clip.components[k];out.push(comp.matchName);
        for(var j=0;j<comp.properties.numItems;j++){
            var field=comp.properties[j];
            out.push([j,field.displayName,field.getValue(),field.areKeyframesSupported()].join('/'));
        }
    }
    return out.join(' | ');
})();
