(function(){
    var p=app.project,s=p.activeSequence,T=Number(s.timebase),a=46013,b=46712,v=s.videoTracks[0];
    var root="D:/传送门/剪辑/视频/";
    function file(n){return File(root+n);}
    var prev=file("第四节_AB效应_绿板桌面螺线管.png"),next=file("第四节_AB效应_右绕与随行相位.mp4");
    if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("序列不符");
    function find(){for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.start.ticks/T===a&&c.end.ticks/T===b)return c;}return null;}
    var old=find();
    if(!old||old.projectItem.getMediaPath()!==prev.fsName||!next.exists)throw Error("原底图或新素材不符");
    var original=old.projectItem;
    var items=p.rootItem.findItemsMatchingMediaPath(next.fsName,1);
    if(!items.length){p.importFiles([next.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(next.fsName,1);}
    if(!items.length)throw Error("导入失败");
    var it=items[0];
    if(it.getInPoint(1).ticks/T!==0||Math.abs(it.getOutPoint(1).ticks/T-(b-a))>.01)throw Error("素材时长不符");
    try{
        v.overwriteClip(it,String(a*T));
        var placed=find();
        if(!placed||placed.projectItem.nodeId!==it.nodeId)throw Error("时间线放置失败");
        var ok=p.save();if(ok!==true&&ok!==0)throw Error("保存失败");
        return [placed.name,a,b].join(" | ");
    } catch(e){v.overwriteClip(original,String(a*T));throw e;}
})();
