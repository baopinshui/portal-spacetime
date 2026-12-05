(function(){
    var p=app.project,s=p.activeSequence,T=Number(s.timebase),base="D:/传送门/剪辑/视频/";
    if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("序列不符");
    var begin=45509,end=46013,edits=[
        [0,"第四节_B门经过_横向俯视定格_弱反光.png","第四节_和乐定义_俯视虚化背景.mp4"],
        [1,"第四节_双门俯视_钟面路径标记.mov","第四节_和乐定义_中英文与释义.png"]
    ];
    function tm(n){var t=new Time();t.ticks=String(Math.round(n*T));return t;}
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
        var it=items[0];

        var initial=Number(it.getInPoint(1).ticks)/T;
        if(e[0]===1)it.setOutPoint(tm(initial+end-begin).seconds,1);
        if(Math.abs((it.getOutPoint(1).ticks-it.getInPoint(1).ticks)/T-(end-begin))>2)throw Error("静帧源出点异常");
        e.push(it);
    }
    var placed=[];
    try{
        for(var i=0;i<edits.length;i++){
            var e=edits[i],track=s.videoTracks[e[0]];
            track.overwriteClip(e[3],String(begin*T));
            var clip=null;for(var j=0;j<track.clips.numItems;j++)if(track.clips[j].start.ticks/T===begin)clip=track.clips[j];
            if(!clip)throw Error("插入失败");
            placed.push(clip);
            if(e[0]===1){
                var opacity=null;
                for(var k=0;k<clip.components.numItems;k++)if(clip.components[k].matchName==="AE.ADBE Opacity")opacity=clip.components[k].properties[0];
                if(!opacity)throw Error("文字图层缺少不透明度");
                opacity.setTimeVarying(true);
                var offset=Number(clip.inPoint.ticks)/T,keys=[[0,0],[10,0],[16,9],[30,89],[38,100]];
                for(var k=0;k<keys.length;k++){var at=tm(offset+keys[k][0]);opacity.addKey(at);opacity.setValueAtKey(at,keys[k][1],false);}
            }
            if(clip.end.ticks/T!==end)clip.end=tm(end);
            if(clip.projectItem.nodeId!==e[3].nodeId||clip.end.ticks/T!==end)
                throw Error("时段不符 "+clip.name);
        }
        var ok=p.save();if(ok!==true&&ok!==0)throw Error("保存失败");
    }catch(err){for(var i=placed.length-1;i>=0;i--)placed[i].remove(false,false);throw err;}
    return "45509–46013，和乐定义";
})();

