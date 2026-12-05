(function(){
    var seq=app.project.activeSequence,T=4233600000;
    app.enableQE();
    var q=qe.project.getActiveSequence(), tr=q.getVideoTrackAt(0), out=[];
    for(var i=0;i<tr.numItems;i++){
        var c=tr.getItemAt(i);
        if(c && c.start && Math.abs(Number(c.start.ticks)/T-62445)<3)out.push(['QE',i,c.name,c.start.ticks/T,c.end.ticks/T].join(' '));
    }
    for(var j=0;j<seq.videoTracks[0].clips.numItems;j++){
        var c=seq.videoTracks[0].clips[j];
        if(Number(c.start.ticks)!==62445*T)continue;
        out.push(['clip',c.name,c.projectItem.getMediaPath(),c.inPoint.ticks,c.outPoint.ticks,c.end.ticks/T].join(' '));
        for(var k=0;k<c.components.numItems;k++)out.push('component '+c.components[k].matchName);
    }
    for(var j=0;j<3;j++){
        var label=['高斯模糊','Gaussian Blur','AE.ADBE Gaussian Blur 2'][j];
        var effect=qe.project.getVideoEffectByName(label);
        out.push(label+' = '+(effect?effect.name:'missing'));
    }
    return out.join(' | ');
})();
