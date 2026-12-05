(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,f=File('D:/传送门/剪辑/视频/第六节_原镜头回放_貌似的结论.mp4');
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
    var tr=s.videoTracks[1],clip=null;
    for(var i=0;i<tr.clips.numItems;i++){
        var c=tr.clips[i];if(c.start.ticks/T===87094&&c.end.ticks/T===87584&&c.projectItem.getMediaPath()===f.fsName)clip=c;
    }
    if(!clip)throw Error('未找到新前景');
    app.enableQE();
    var qt=qe.project.getActiveSequence().getVideoTrackAt(1),qc=null;
    for(var j=0;j<qt.numItems;j++){
        var c=qt.getItemAt(j);if(c&&c.start&&c.start.ticks/T===87094&&c.end.ticks/T===87584)qc=c;
    }
    var effect=qe.project.getVideoEffectByName('裁剪')||qe.project.getVideoEffectByName('Crop');
    if(!qc||!effect)throw Error('无裁剪效果');
    if(clip.components.numItems===2)qc.addVideoEffect(effect);
    var fx=clip.components[2],props=fx.properties,log=[],left=null,right=null;
    for(var j=0;j<props.numItems;j++){
        var a=props[j];log.push(a.displayName+'='+a.getValue());
        if(/左|Left/.test(a.displayName))left=a;if(/右|Right/.test(a.displayName))right=a;
    }
    if(!left||!right)throw Error('无水平裁剪属性 '+log.join('/'));
    var percent=(1-1298/(1920*866/1080))*50;
    left.setValue(percent,true);right.setValue(percent,true);
    var r=p.save();if(r!==0&&r!==true)throw Error('save');
    return fx.matchName+' '+log.join('/')+' crop='+left.getValue()+' / '+right.getValue();
})();
