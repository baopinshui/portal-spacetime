(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-timelike/',folder='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj'),start,end;
 var pairs=[[129515, 129865, 1, "第八节_回望中心柱与柱坐标度规_场景参数.mov", "第八节_回望中心柱与柱坐标度规_场景参数_随虚化下移.mov"], [129865, 130202, 1, "第八节_环形房间自由涡场_场景参数.mov", "第八节_环形房间自由涡场_场景参数_随虚化下移.mov"], [130202, 130640, 1, "第八节_零测地线的重参数化_场景参数.mov", "第八节_零测地线的重参数化_场景参数_随虚化下移.mov"], [131578, 132494, 1, "第八节_四矢量的尺度变换与柱钟_黄字加绕两圈_场景参数.mov", "第八节_四矢量的尺度变换与柱钟_黄字加绕两圈_场景参数_随虚化下移.mov"], [132494, 133167, 0, "第八节_自由释放与类时测地线.mp4", "第八节_自由释放与类时测地线_解析式.mp4"], [132494, 133167, 1, "第八节_自由释放与类时测地线_场景参数.mov", "第八节_自由释放与类时测地线_解析式_双左三角_场景参数.mov"]];
 if(!s||p.path!==project.fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('工程或序列有变');
 if(s.end/T!==168438)throw Error("sequence changed");var total=s.end,ptr=s.getPlayerPosition().ticks,sel=s.getSelection(),markIn=s.getInPoint(),markOut=s.getOutPoint(),work=[];
 function save(){var t=p.save();if(t!==0&&t!==true)throw Error('保存失败');}
 function restore(){
   for(var j=0;j<work.length;j++)if(work[j].c.isSelected()!==work[j].selected)work[j].c.setSelected(work[j].selected,1);
   s.setPlayerPosition(ptr);
 }
 function exact(c){
   return c&&c.start.ticks/T===start&&c.end.ticks/T===end&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===end-start&&!c.disabled;
 }
 for(var z=0;z<pairs.length;z++){
    start=pairs[z][0];end=pairs[z][1];var j=pairs[z][2],old=pairs[z][3],fresh=pairs[z][4],src=File(folder+old),dst=File(folder+fresh);
    if(!dst.exists||!src.exists||s.videoTracks[j].isLocked())throw Error('素材或轨道不可用 '+j);
    var target=null,uses=0;
    for(var q=0;q<p.sequences.numSequences;q++){var seq=p.sequences[q];
      for(var v=0;v<seq.videoTracks.numTracks;v++){var tr=seq.videoTracks[v];
        for(var n=0;n<tr.clips.numItems;n++){var c=tr.clips[n];
          if(!c.projectItem||c.projectItem.getMediaPath()!==src.fsName)continue;
          uses++;if(seq.sequenceID===s.sequenceID&&v===j&&exact(c))target=c;
    }}}
    if(uses!==1||!target||!target.projectItem.canChangeMediaPath())throw Error('剪辑点或素材使用情况有变 '+old);
    work.push({a:start,b:end,c:target,selected:target.isSelected(),src:src,dst:dst,old:old,fresh:fresh,bin:target.projectItem.name,track:target.name});
 }
 var disk=File(dir+'follow-before-disk.prproj'),live=File(dir+'follow-before-live.prproj');
 if(disk.exists||live.exists||!project.copy(disk.fsName))throw Error('磁盘备份失败');
 save();if(!project.copy(live.fsName))throw Error('实时备份失败');
 var done=[];
 try{
   for(var i=0;i<work.length;i++){
     var item=work[i],it=item.c.projectItem;start=item.a;end=item.b;done.push(item);
     it.changeMediaPath(item.dst.fsName,true);
     if(it.isOffline()||it.getMediaPath()!==item.dst.fsName||!exact(item.c)||it.getOutPoint(1).ticks/T!==end-start||it.getInPoint(1).ticks/T!==0)throw Error('素材重连异常 '+item.fresh);
     if(item.bin===item.old)it.name=item.fresh;
     if(item.track===item.old)item.c.name=item.fresh;
   }
   if(Number(s.end)!==Number(total)||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列总长或标记改变');
   restore();save();
 }catch(err){
   for(var i=done.length-1;i>=0;i--){var item=done[i],it=item.c.projectItem;it.changeMediaPath(item.src.fsName,true);it.name=item.bin;item.c.name=item.track;}
   restore();save();throw err;
 }
 return ['Relinked',done.length,'media',ptr/T,total/T,sel.length,s.getSelection().length].join(' ');
})()