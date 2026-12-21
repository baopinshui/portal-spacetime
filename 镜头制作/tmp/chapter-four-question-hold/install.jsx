(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,first=59651,end=59722,base='D:/传送门/';
    var project=File(base+'剪辑/传送门.prproj'),folder=base+'剪辑/视频/';
    var assets=['第四节_三种出射_末帧定格.mp4','第四节_三种出射_白色问号.png'];
    function tm(frame){var t=new Time();t.ticks=String(Math.round(frame*T));return t;}
    function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
    if(p.path!==project.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('工程不匹配');
    var prev=false,next=false,oldPos=s.getPlayerPosition().ticks;
    for(var k=0;k<2;k++){
        var tr=s.videoTracks[k];
        for(var j=0;j<tr.clips.numItems;j++){
            var c=tr.clips[j],a=c.start.ticks/T,b=c.end.ticks/T,path=c.projectItem.getMediaPath();
            if(a<end+(k===1?2:0)&&b>first)throw Error('空档已有素材 '+c.name);
            if(k===0&&b===first&&path===File(folder+'第四节_立柱正视与棋盘方块出射.mp4').fsName&&Number(c.outPoint.ticks)===291*T)prev=true;
            if(k===0&&a===end&&path===File(folder+'第五节_地面标题与双门标识.mp4').fsName)next=true;
        }
    }
    if(!prev||!next)throw Error('前后剪辑点有变动');
    save();
    if(!project.copy(base+'tmp/chapter-four-question-hold/install-before.prproj'))throw Error('备份失败');
    var items=[];
    try{
        for(var k=0;k<2;k++){
            var path=File(folder+assets[k]).fsName,match=p.rootItem.findItemsMatchingMediaPath(path,1);
            if(!match.length){p.importFiles([path],true,p.rootItem,false);match=p.rootItem.findItemsMatchingMediaPath(path,1);}
            if(!match.length)throw Error('导入失败 '+assets[k]);
            var it=match[0],ip=Number(it.getInPoint(1).ticks)/T;
            if(k===1)it.setOutPoint(tm(ip+end-first).seconds,1);
            var dur=Number(it.getOutPoint(1).ticks)/T-ip;
            if(Math.abs(dur-(end-first))>(k===0?0:2))throw Error('素材时长异常 '+dur);
            items.push(it);
        }
        for(var k=0;k<2;k++){
            var tr=s.videoTracks[k],inserted=null;
            tr.overwriteClip(items[k],tm(first).ticks);
            for(var j=0;j<tr.clips.numItems;j++){
                var c=tr.clips[j];
                if(c.projectItem.nodeId===items[k].nodeId&&Number(c.start.ticks)===first*T)inserted=c;
            }
            if(!inserted)throw Error('未找到新片段 '+assets[k]);
            if(k===1&&Number(inserted.end.ticks)!==end*T)inserted.end=tm(end);
            if(Number(inserted.end.ticks)!==end*T)throw Error('新片段结束位置错误 '+assets[k]);
        }
        s.setPlayerPosition(tm(59686).ticks);save();
    }catch(e){
        for(var k=0;k<items.length;k++){
            var tr=s.videoTracks[k];
            for(var j=tr.clips.numItems-1;j>=0;j--){var c=tr.clips[j];if(c.projectItem.nodeId===items[k].nodeId&&Number(c.start.ticks)===first*T)c.remove(false,false);}
        }
        s.setPlayerPosition(oldPos);save();throw e;
    }
    return 'Saved V1 and V2 from '+first+' to '+end+'; playhead '+s.getPlayerPosition().ticks/T;
})();
