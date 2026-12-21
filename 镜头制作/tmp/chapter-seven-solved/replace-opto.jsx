(function(){
    var p=app.project,s=p.activeSequence,T=4233600000;
    var root='D:/传送门/',media=root+'剪辑/视频/',dir=root+'tmp/chapter-seven-solved/';
    if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==File(root+'剪辑/传送门.prproj').fsName)throw Error('工程或序列不符');
    var end=122743, begin=122452;
    var shots=[
        {v:1,oldAt:begin,at:begin,old:'第七节_答案_传送门原图_白框.mov',fresh:'第七节_答案_optozorax原片_白框.mov'},
        {v:2,oldAt:begin+212,at:begin+73,old:'第七节_答案_解决了落印_缩放.mov',fresh:'第七节_答案_四分之一处落印.mov'}
    ];
    function frame(t){return Math.round(Number(t.ticks)/T);}
    function items(v){
        var clips=s.videoTracks[v].clips,out=[];
        for(var j=0;j<clips.numItems;j++)if(frame(clips[j].start)<end&&frame(clips[j].end)>begin)out.push(clips[j]);
        return out;
    }
    function match(row,at,name){
        var c=items(row.v);
        return c.length===1 && !c[0].disabled && frame(c[0].start)===at && frame(c[0].end)===end &&
            frame(c[0].inPoint)===0 && frame(c[0].outPoint)===end-at &&
            c[0].projectItem.getMediaPath()===File(media+name).fsName;
    }
    function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
    if(match(shots[0],shots[0].at,shots[0].fresh)&&match(shots[1],shots[1].at,shots[1].fresh))return '已经同步';
    for(var i=0;i<shots.length;i++){
        var row=shots[i];
        if(!match(row,row.oldAt,row.old))throw Error('该轨已有其他编辑 V'+(row.v+1));
        row.before=items(row.v)[0].projectItem;
        if(!File(media+row.fresh).exists)throw Error('缺少 '+row.fresh);
    }
    var pos=s.getPlayerPosition().ticks,backup=File(dir+'更换原片和提前落印前.prproj');
    save();if(!backup.exists&&!File(p.path).copy(backup.fsName))throw Error('备份失败');
    for(i=0;i<shots.length;i++){
        row=shots[i];
        var path=File(media+row.fresh).fsName,refs=p.rootItem.findItemsMatchingMediaPath(path,1);
        if(!refs.length){p.importFiles([path],true,p.rootItem,false);refs=p.rootItem.findItemsMatchingMediaPath(path,1);}
        if(refs.length!==1||frame(refs[0].getInPoint(1))!==0||frame(refs[0].getOutPoint(1))!==end-row.at)throw Error('素材时长不符 '+path);
        row.after=refs[0];
    }
    var touched=[];
    try{
        for(i=0;i<shots.length;i++){
            row=shots[i];touched.push(row);
            s.videoTracks[row.v].overwriteClip(row.after,String(row.at*T));
            if(!match(row,row.at,row.fresh))throw Error('替换后剪点不符 V'+(row.v+1));
        }
        s.setPlayerPosition(pos);save();
    }catch(e){
        for(i=touched.length-1;i>=0;i--){
            row=touched[i];var list=items(row.v);
            for(var j=list.length-1;j>=0;j--)if(list[j].projectItem.nodeId===row.after.nodeId)list[j].remove(false,false);
            if(!match(row,row.oldAt,row.old))s.videoTracks[row.v].overwriteClip(row.before,String(row.oldAt*T));
        }
        s.setPlayerPosition(pos);save();throw e;
    }
    return '已更新原片与印章 '+shots[1].at+'..'+end;
})()
