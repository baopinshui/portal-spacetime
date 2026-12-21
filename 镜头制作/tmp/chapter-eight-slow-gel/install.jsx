(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-slow-gel/',base='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj'),backup=File(dir+'before.prproj');
 if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==project.fsName)throw Error('工程或序列有变');
 var f=File(dir+'edits.json');f.encoding='UTF-8';
 if(!f.open('r'))throw Error('无法读取素材表');var rows=eval('('+f.read()+')');f.close();
 var tr=s.videoTracks[0],pos=s.getPlayerPosition().ticks,clip=null,uses=0;
 function fr(t){return Math.round(t.ticks/T);}
 function scan(track,l,r){
    var list=[];for(var n=0;n<track.clips.numItems;n++){var a=track.clips[n];if(fr(a.end)>l&&fr(a.start)<r)list.push(a);}
    return list;
 }
 function save(){var result=p.save();if(result!==0&&result!==true)throw Error('保存失败');}
 function check(c,row,path){return c&&fr(c.start)===row[0]&&fr(c.end)===row[1]&&fr(c.inPoint)===0&&fr(c.outPoint)===row[1]-row[0]&&!c.disabled&&c.getSpeed()===1&&c.projectItem.getMediaPath()===path.fsName;}
 var old=File(base+rows[0][2]),bridge=File(base+rows[0][3]),slow=File(base+rows[1][3]);
 if(!bridge.exists||!slow.exists||tr.isLocked()||backup.exists)throw Error('检查素材或备份');
 for(var q=0;q<p.sequences.numSequences;q++){
   var seq=p.sequences[q];
   for(var v=0;v<seq.videoTracks.numTracks;v++){
     var track=seq.videoTracks[v];
     if(seq.sequenceID===s.sequenceID&&scan(track,137929,138253).length)throw Error('低速时段已有剪辑');
     for(var j=0;j<track.clips.numItems;j++){
        var c=track.clips[j];
        if(!c.projectItem||c.projectItem.getMediaPath()!==old.fsName)continue;
        uses++;if(seq.sequenceID===s.sequenceID&&v===0&&check(c,rows[0],old))clip=c;
     }
   }
 }
 if(uses!==1||!clip||!clip.projectItem.canChangeMediaPath())throw Error('上一镜已变化');
 save();if(!project.copy(backup.fsName)||backup.length!==project.length)throw Error('备份失败');
 var hits=p.rootItem.findItemsMatchingMediaPath(slow.fsName,1);
 if(!hits.length){p.importFiles([slow.fsName],true,p.rootItem,false);hits=p.rootItem.findItemsMatchingMediaPath(slow.fsName,1);}
 if(hits.length!==1||fr(hits[0].getInPoint(1))!==0||fr(hits[0].getOutPoint(1))!==324)throw Error('新素材帧数不匹配');
 var it=clip.projectItem,olditem=it.name,oldname=clip.name;
 try{
    it.changeMediaPath(bridge.fsName,true);
    if(it.isOffline()||!check(clip,rows[0],bridge))throw Error('转场替换异常');
    it.name=rows[0][3];if(oldname===rows[0][2])clip.name=rows[0][3];
    tr.overwriteClip(hits[0],String(T*137929));
    var made=scan(tr,137929,138253);
    if(made.length!==1||!check(made[0],rows[1],slow)||!check(clip,rows[0],bridge))throw Error('新剪辑范围异常');
    s.setPlayerPosition(pos);save();
 }catch(err){
    var extra=scan(tr,137929,138253);
    for(var n=extra.length-1;n>=0;n--)if(extra[n].projectItem.nodeId===hits[0].nodeId)extra[n].remove(false,false);
    it.changeMediaPath(old.fsName,true);it.name=olditem;clip.name=oldname;s.setPlayerPosition(pos);save();throw err;
 }
 return '已保存低速正俯视 137929..138253，播放头 '+pos/T;
})()
