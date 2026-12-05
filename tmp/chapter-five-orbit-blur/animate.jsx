(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,clip=null;
    var file=File('D:/传送门/剪辑/视频/第五节_静止双门与定域网格缓绕.mp4');
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门')throw Error('工程不符');
    var tr=s.videoTracks[0];
    for(var i=0;i<tr.clips.numItems;i++){
        var c=tr.clips[i];if(c.start.ticks/T===62445&&c.end.ticks/T===63856&&c.projectItem.getMediaPath()===file.fsName)clip=c;
    }
    if(!clip||Number(clip.inPoint.ticks)!==0||clip.components.numItems!==3)throw Error('剪辑发生变化');
    var fx=clip.components[2],blur=fx.properties[0];
    if(fx.matchName!=='AE.ADBE Gaussian Blur 2'||!blur.areKeyframesSupported()||blur.isTimeVarying())throw Error('效果状态不符');
    var peak=42,keys=[];
    function clock(frame){var t=new Time();t.ticks=String(frame*T);return t;}
    function smooth(t){return t*t*t*(10+t*(-15+6*t));}
    for(var i=0;i<=6;i++)keys.push([7*i,peak*smooth(i/6)]);
    for(var i=0;i<=6;i++)keys.push([1362+8*i,peak*(1-smooth(i/6))]);
    blur.setTimeVarying(true);
    for(var i=0;i<keys.length;i++){
        var x=keys[i],at=clock(x[0]);blur.addKey(at);blur.setValueAtKey(at,x[1],i===keys.length-1);
    }
    var report=[];
    for(var i=0;i<keys.length;i++){
        var x=keys[i],v=blur.getValueAtTime(clock(x[0]));
        if(Math.abs(v-x[1])>.02)throw Error('关键帧不符 '+x[0]+' '+v);
    }
    for(var i=0,frames=[0,21,42,620,1362,1386,1410];i<frames.length;i++)report.push(frames[i]+'='+blur.getValueAtTime(clock(frames[i])));
    if(Math.abs(blur.getValueAtTime(clock(620))-peak)>.02)throw Error('中段模糊不符');
    var pos=s.getPlayerPosition().ticks;
    s.setPlayerPosition(Number(pos)>=62444*T&&Number(pos)<63856*T?pos:String(62444*T));
    var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');
    return 'SAVED '+report.join(' / ');
})();
