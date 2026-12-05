(function(){
    var p=app.project,s=p.activeSequence,T=Number(s.timebase),base="D:/传送门/剪辑/视频/";
    if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("序列不符");
    var edits=[
        [0,29723,30077,"第三节_门框能量与主压强_环绕延续.mp4","第三节_门框静能与主压强体渲染.mp4"],
        [1,28319,30077,"第三节_三维门框能动张量.mov","第三节_门框张量推导与体绘图例.mov"]
    ];
    function find(e){
        var list=s.videoTracks[e[0]].clips;
        for(var i=0;i<list.numItems;i++)if(list[i].start.ticks/T===e[1])return list[i];
        throw Error("未找到目标片段 "+e[1]);
    }
    for(var i=0;i<edits.length;i++){
        var e=edits[i],c=find(e),f=File(base+e[4]);
        if(c.end.ticks/T!==e[2]||c.inPoint.ticks/T!==0||c.projectItem.getMediaPath()!==File(base+e[3]).fsName)
            throw Error("原镜头发生变化 "+e[3]);
        if(!f.exists)throw Error("缺素材 "+f.name);
        var found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
        if(!found.length){p.importFiles([f.fsName],true,p.rootItem,false);found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
        if(!found.length)throw Error("无法导入 "+f.fsName);
        e.push(found[0],c.projectItem);
    }
    var count=0;
    try{
        for(var i=0;i<edits.length;i++){
            var e=edits[i];
            s.videoTracks[e[0]].overwriteClip(e[5],String(e[1]*T));
            count++;
            var c=find(e);
            if(c.end.ticks/T!==e[2]||c.outPoint.ticks/T!==e[2]-e[1]||c.projectItem.nodeId!==e[5].nodeId)throw Error("片段长度异常");
        }
        var result=p.save();if(result!==true&&result!==0)throw Error("保存未完成");
    }catch(err){
        for(var j=count-1;j>=0;j--){var e=edits[j];s.videoTracks[e[0]].overwriteClip(e[6],String(e[1]*T));}
        throw err;
    }
    return "两段素材已就位";
})();
