(function(){
    var p=app.project,s=p.activeSequence,T=Number(s.timebase),base="D:/传送门/剪辑/视频/";
    if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("序列不符");
    var begin=46712,end=47094,edits=[[0,"第四节_AB效应_右绕与随行相位_去说明文字.mp4","第四节_同桌对照_门扫过方块.mp4"]];
    for(var i=0;i<edits.length;i++){
        var e=edits[i],list=s.videoTracks[e[0]].clips,joined=false;
        for(var j=0;j<list.numItems;j++){
            var c=list[j],a=c.start.ticks/T,b=c.end.ticks/T;
            if(a<end&&b>begin)throw Error("区间已占用 "+c.name);
            if(b===begin&&c.projectItem.getMediaPath()===File(base+e[1]).fsName)joined=true;
        }
        if(!joined)throw Error("上一个镜头已变更");
        var f=File(base+e[2]);if(!f.exists)throw Error("缺少素材 "+e[2]);
        var items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
        if(!items.length){p.importFiles([f.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
        if(!items.length)throw Error("无法导入 "+e[2]);
        e.push(items[0]);
    }
    var placed=[];
    try{
        for(var i=0;i<edits.length;i++){
            var e=edits[i],track=s.videoTracks[e[0]];
            track.overwriteClip(e[3],String(begin*T));
            var clip=null;for(var j=0;j<track.clips.numItems;j++)if(track.clips[j].start.ticks/T===begin)clip=track.clips[j];
            if(!clip)throw Error("插入失败");
            placed.push(clip);
            if(clip.projectItem.nodeId!==e[3].nodeId||clip.end.ticks/T!==end||clip.inPoint.ticks/T!==0)
                throw Error("时段不符 "+clip.name);
        }
        var ok=p.save();if(ok!==true&&ok!==0)throw Error("保存失败");
    }catch(err){for(var i=placed.length-1;i>=0;i--)placed[i].remove(false,false);throw err;}
    return "46712–47094，同桌双门扫过方块";
})();

