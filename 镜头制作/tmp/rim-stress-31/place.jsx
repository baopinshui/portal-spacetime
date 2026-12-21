(function () {
    var p=app.project, s=p.activeSequence, T=Number(s.timebase);
    var base="D:/传送门/剪辑/视频/";
    if (p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName || s.name!=="传送门" || T!==4233600000)
        throw Error("当前工程或序列不符");
    function findClip(track, begin) {
        var items=s.videoTracks[track].clips;
        for(var i=0;i<items.numItems;i++)
            if(items[i].start.ticks/T===begin)return items[i];
        return null;
    }
    var prev=findClip(0,28202);
    if(!prev || prev.end.ticks/T!==29723 || prev.projectItem.getMediaPath()!==File(base+"第三节_平滑回望与静态环绕A门.mp4").fsName)
        throw Error("原环绕镜头的位置已变化");
    var edits=[[0,29723,30077,"第三节_门框能量与主压强_环绕延续.mp4"],
               [1,28319,30077,"第三节_三维门框能动张量推导.mov"]];
    var entered=[];
    for(var k=0;k<edits.length;k++){
        var e=edits[k], list=s.videoTracks[e[0]].clips;
        for(var j=0;j<list.numItems;j++)
            if(list[j].start.ticks/T<e[2] && list[j].end.ticks/T>e[1])
                throw Error("目标轨道已占用 "+e[0]+" "+list[j].name);
        var f=File(base+e[3]);if(!f.exists)throw Error("缺素材 "+f.name);
        var assets=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
        if(!assets.length){p.importFiles([f.fsName],true,p.rootItem,false);assets=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
        if(!assets.length)throw Error("导入失败 "+f.name);
        e.push(assets[0]);
    }
    try{
        for(var k=0;k<edits.length;k++){
            var e=edits[k];s.videoTracks[e[0]].overwriteClip(e[4],String(T*e[1]));
            var clip=findClip(e[0],e[1]);if(!clip)throw Error("片段缺失");entered.push(clip);
            if(clip.end.ticks/T!==e[2] || clip.inPoint.ticks/T!==0 || clip.projectItem.nodeId!==e[4].nodeId)
                throw Error("片段边界不符 "+clip.end.ticks/T);
        }
        var b=p.save();if(b!==true && b!==0)throw Error("无法保存");
    }catch(err){for(var i=entered.length-1;i>=0;i--)entered[i].remove(false,false);throw err;}
    return "V2 28319–30077; V1 29723–30077";
})();
