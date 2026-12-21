(function () {
    var p=app.project, s=p.activeSequence, dir="D:/传送门/剪辑/视频/", T=Number(s.timebase);
    if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门")throw Error("序列不符");
    var file=File(dir+"第三节_门框张量推导与主压强图例.mov"), list=s.videoTracks[1].clips;
    if(!file.exists)throw Error("缺公式素材");
    for(var i=0;i<list.numItems;i++){
        var c=list[i],it=c.projectItem;
        if(c.start.ticks/T!==28319 || c.end.ticks/T!==30077)continue;
        if(it.getMediaPath()!==File(dir+"第三节_门框张量推导与体绘图例.mov").fsName)throw Error("素材已变更");
        if(!it.canChangeMediaPath())throw Error("素材无法重新链接");
        it.changeMediaPath(file.fsName,true);
        if(it.getMediaPath()!==file.fsName || c.end.ticks/T!==30077)throw Error("重新链接失败");
        it.name="第三节_门框张量推导与主压强图例";return p.save();
    }
    throw Error("未找到公式片段");
})();

