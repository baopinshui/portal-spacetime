(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-clock-orbit/',base='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj'),backup=File(dir+'before.prproj');
 if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==project.fsName)throw Error('工程或序列有变');
 var f=File(dir+'edits.json');f.encoding='UTF-8';
 if(!f.open('r'))throw Error('无法读取素材表');var rows=eval('('+f.read()+')');f.close();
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
 var fgTrack=s.videoTracks[1].clips,found=false;
 for(var h=0;h<fgTrack.numItems;h++){var c=fgTrack[h];if(c.start.ticks/T===130033&&c.end.ticks/T===130614&&c.projectItem.getMediaPath()===File(base+'第八节_纯法向平动加速推导原镜回放.mp4').fsName)found=true;}
 if(!found)throw Error('前景有变化');
 if(backup.exists)throw Error('本次备份已存在');
 function save(){var result=p.save();if(result!==0&&result!==true)throw Error('工程保存失败');}
 save();if(!project.copy(backup.fsName))throw Error('备份失败');
 var done=[];
 try{
   for(var j=0;j<work.length;j++){var item=work[j],c=item[0],it=c.projectItem,row=item[3];done.push(item);
     it.changeMediaPath(item[2].fsName,true);
     if(it.isOffline()||it.getMediaPath()!==item[2].fsName||c.end.ticks/T!==row[1]||it.getOutPoint(1).ticks/T!==row[1]-row[0])throw Error('重连异常 '+row[3]);
     it.name=row[3];if(item[5]===row[2])c.name=row[3];
   }
   s.setPlayerPosition(pos);save();
 }catch(err){
   for(var j=done.length-1;j>=0;j--){var item=done[j],c=item[0],it=c.projectItem;it.changeMediaPath(item[1].fsName,true);it.name=item[4];c.name=item[5];}
   s.setPlayerPosition(pos);save();throw err;
 }
 return 'Relinked '+done.length+' media. Playhead '+s.getPlayerPosition().ticks/T;
})();
