(function(){
    var p=app.project,s=p.activeSequence,T=Number(s.timebase),base="D:/传送门/剪辑/视频/";
    if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("序列不符");
    var first=45509,change=46013,last=46712;
    function tm(n){var t=new Time();t.ticks=String(n*T);return t;}
    function media(name){return File(base+name);}
    function findClip(track,name,a,b){
        var clips=track.clips;
        for(var j=0;j<clips.numItems;j++){
            var c=clips[j];
            if(c.start.ticks/T===a&&c.end.ticks/T===b&&c.projectItem.getMediaPath()===media(name).fsName)return c;
        }
        throw Error("未定位 "+name);
    }
    var v=s.videoTracks[0],title=findClip(s.videoTracks[1],"第四节_和乐定义_中英文与释义.png",first,change);
    var old="第四节_和乐定义_俯视虚化背景.mp4",newName="第四节_和乐定义_叠化到螺线管桌面.mp4",still="第四节_AB效应_绿板桌面螺线管.png";
    var bg=findClip(v,old,first,change),source=bg.projectItem,oldName=source.name,opacity=null;
    for(var j=0;j<v.clips.numItems;j++)if(v.clips[j].start.ticks/T<last&&v.clips[j].end.ticks/T>change)throw Error("V1已有内容");
    for(var j=0;j<title.components.numItems;j++)if(title.components[j].matchName==="AE.ADBE Opacity")opacity=title.components[j].properties[0];
    if(!opacity||!source.canChangeMediaPath()||!media(newName).exists||!media(still).exists)throw Error("素材不符");
    var offset=Number(title.inPoint.ticks)/T, times=[[458,100],[472,85],[494,10],[503,0]];
    var prior=opacity.getKeys();
    if(prior)for(var j=0;j<prior.length;j++)if(Number(prior[j].ticks)/T>=offset+458)throw Error("已有末段动画");
    var png=media(still),items=p.rootItem.findItemsMatchingMediaPath(png.fsName,1);
    if(!items.length){p.importFiles([png.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(png.fsName,1);}
    if(!items.length)throw Error("导入桌面失败");
    var item=items[0],itrim=Number(item.getInPoint(1).ticks)/T;
    item.setOutPoint(tm(itrim+last-change).seconds,1);
    if(Math.abs((Number(item.getOutPoint(1).ticks)-Number(item.getInPoint(1).ticks))/T-(last-change))>2)throw Error("静帧时长错误");
    var placed=null,added=0;
    try{
        source.changeMediaPath(media(newName).fsName,true);
        if(source.getMediaPath()!==media(newName).fsName||bg.end.ticks/T!==change)throw Error("替换背景失败");
        source.name=newName;
        v.overwriteClip(item,tm(change).ticks);
        for(var j=0;j<v.clips.numItems;j++)if(v.clips[j].start.ticks/T===change&&v.clips[j].projectItem.nodeId===item.nodeId)placed=v.clips[j];
        if(!placed)throw Error("未插入桌面静帧");
        if(placed.end.ticks/T!==last)placed.end=tm(last);
        if(placed.end.ticks/T!==last)throw Error("桌面时长错误");
        for(var k=0;k<times.length;k++){var at=tm(offset+times[k][0]);opacity.addKey(at);added++;opacity.setValueAtKey(at,times[k][1],false);}
        var saved=p.save();if(saved!==true&&saved!==0)throw Error("保存失败");
        return "45509–46013 过渡，46013–46712 桌面";
    }catch(e){
        if(placed)placed.remove(false,false);
        for(var j=0;j<added;j++)opacity.removeKey(tm(offset+times[j][0]));
        if(source.getMediaPath()===media(newName).fsName){source.changeMediaPath(media(old).fsName,true);source.name=oldName;}
        throw e;
    }
})();
