(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/flip-fade-1218/sign-light/',folder='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj');
 var jobs=[[160260, 160711, "第九节_钢块反弹叠化到双门翻转.mp4", "第九节_钢块反弹叠化到双门翻转_门牌光照连续.mp4"], [160711, 161028, "第六节_双门复合运动接竖轴翻转_光谱渐变.mp4", "第六节_双门复合运动接竖轴翻转_光谱渐变_门牌光照连续.mp4"]];
 if(!s||p.path!==project.fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('工程或序列有变');
 var total=s.end,ptr=s.getPlayerPosition().ticks,sel=s.getSelection(),markIn=s.getInPoint(),markOut=s.getOutPoint(),work=[];
 function save(){var t=p.save();if(t!==0&&t!==true)throw Error('保存失败');}
 function restore(){
   for(var j=0;j<work.length;j++)if(work[j].c.isSelected()!==work[j].selected)work[j].c.setSelected(work[j].selected,1);
   s.setPlayerPosition(ptr);
 }
 function exact(c,row){
   return c&&c.start.ticks/T===row[0]&&c.end.ticks/T===row[1]&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===row[1]-row[0]&&!c.disabled;
 }
 if(s.videoTracks[0].isLocked()||jobs.length!==2||jobs[0][0]!==160260||jobs[1][1]!==161028)throw Error('轨道或区间异常');
 var byPath={};
 for(var j=0;j<jobs.length;j++){
    var row=jobs[j],src=File(folder+row[2]),dst=File(folder+row[3]);
    if(!dst.exists||!src.exists||row[1]<=row[0]||(j&&jobs[j-1][1]!==row[0]))throw Error('剪点或素材异常 '+j);
    var entry={row:row,src:src,dst:dst,uses:0,old:row[2],fresh:row[3]};
    byPath[src.fsName]=entry;work.push(entry);
 }
 for(var q=0;q<p.sequences.numSequences;q++){
    var seq=p.sequences[q];
    for(var v=0;v<seq.videoTracks.numTracks;v++){
      var clips=seq.videoTracks[v].clips;
      for(var n=0;n<clips.numItems;n++){
        var c=clips[n];if(!c.projectItem)continue;
        var e=byPath[c.projectItem.getMediaPath()];if(!e)continue;
        e.uses++;
        if(seq.sequenceID===s.sequenceID&&v===0&&exact(c,e.row)){
          e.c=c;e.selected=c.isSelected();e.bin=c.projectItem.name;e.track=c.name;
        }
      }
    }
 }
 for(var z=0;z<work.length;z++){
   var x=work[z];
   if(x.uses!==1||!x.c||!x.c.projectItem.canChangeMediaPath())throw Error('剪点或引用有变 '+x.old);
 }
 var disk=File(dir+'before-disk.prproj'),live=File(dir+'before-live.prproj');
 if(disk.exists||live.exists||!project.copy(disk.fsName))throw Error('磁盘备份失败');
 save();if(!project.copy(live.fsName))throw Error('实时备份失败');
 var done=[];
 try{
   for(var i=0;i<work.length;i++){
     var item=work[i],it=item.c.projectItem;done.push(item);
     it.changeMediaPath(item.dst.fsName,true);
     if(it.isOffline()||it.getMediaPath()!==item.dst.fsName||!exact(item.c,item.row)||it.getOutPoint(1).ticks/T!==item.row[1]-item.row[0]||it.getInPoint(1).ticks/T!==0)throw Error('素材重连异常 '+item.fresh);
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

