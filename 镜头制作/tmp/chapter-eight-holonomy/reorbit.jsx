(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-holonomy/',base='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj'),backup=File(dir+'before-orbit.prproj');
 if(!s||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==project.fsName)throw Error('工程或序列有变');
 var rows=[[128332,128637,'第八节_大小的和乐_Weyl几何_绕柱升格.mp4','第八节_大小的和乐_Weyl几何_定轨绕柱升格.mp4']];
 var work=[],pos=s.getPlayerPosition().ticks;
 for(var j=0;j<rows.length;j++){
    var row=rows[j],old=File(base+row[2]),fresh=File(base+row[3]),target=null,uses=0;
    if(!fresh.exists)throw Error('缺少 '+row[3]);
    for(var q=0;q<p.sequences.numSequences;q++){var seq=p.sequences[q];
      for(var v=0;v<seq.videoTracks.numTracks;v++){var tr=seq.videoTracks[v];
        for(var n=0;n<tr.clips.numItems;n++){var c=tr.clips[n];
          if(!c.projectItem||c.projectItem.getMediaPath()!==old.fsName)continue;
          uses++;if(seq.sequenceID===s.sequenceID&&v===0&&c.start.ticks/T===row[0]&&c.end.ticks/T===row[1]&&
                         c.inPoint.ticks/T===0&&c.outPoint.ticks/T===row[1]-row[0])target=c;
    }}}
    if(uses!==1||!target||!target.projectItem.canChangeMediaPath())throw Error('剪辑点或素材使用情况有变 '+row[2]);
    work.push([target,old,fresh,row,target.projectItem.name,target.name]);
 }
 var duration=s.end,selected=target.isSelected();
 if(backup.exists)throw Error('本次备份已存在');
 function save(){var result=p.save();if(result!==0&&result!==true)throw Error('工程保存失败');}
 save();if(!project.copy(backup.fsName))throw Error('备份失败');
 var done=[];
 try{
   for(var j=0;j<work.length;j++){var item=work[j],c=item[0],it=c.projectItem,row=item[3];done.push(item);
     it.changeMediaPath(item[2].fsName,true);
     if(it.isOffline()||it.getMediaPath()!==item[2].fsName||c.end.ticks/T!==row[1]||it.getOutPoint(1).ticks/T!==row[1]-row[0])throw Error('重连异常 '+row[3]);
     if(item[4]===row[2])it.name=row[3];if(item[5]===row[2])c.name=row[3];
   }
   if(Number(s.end)!==Number(duration)||target.start.ticks/T!==128332||target.inPoint.ticks/T!==0||target.outPoint.ticks/T!==305)throw Error('边界改变');
   if(target.isSelected()!==selected)target.setSelected(selected,1);
   s.setPlayerPosition(pos);save();
 }catch(err){
   for(var j=done.length-1;j>=0;j--){var item=done[j],c=item[0],it=c.projectItem;it.changeMediaPath(item[1].fsName,true);it.name=item[4];c.name=item[5];}
   s.setPlayerPosition(pos);save();throw err;
 }
 return 'Relinked '+done.length+' media. Playhead '+s.getPlayerPosition().ticks/T;
})();
