(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-seven-rigid-desk/',media='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj');
 if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==project.fsName)throw Error('工程或序列不符');
 var json=File(dir+'revision.json');json.encoding='UTF-8';if(!json.open('r'))throw Error('缺少核验清单');
 var rows=JSON.parse(json.read());json.close();
 function frame(t){return Math.round(Number(t.ticks)/T);}
 function save(){var r=p.save();if(r!==true&&r!==0)throw Error('工程保存失败');}
 var work=[],cursor=s.getPlayerPosition().ticks;
 for(var j=0;j<rows.length;j++){
   var row=rows[j],old=File(media+row[3]),fresh=File(media+row[4]),uses=0,clip=null;
   if(!fresh.exists)throw Error('素材不存在 '+row[4]);
   for(var q=0;q<p.sequences.numSequences;q++){
     var seq=p.sequences[q];
     for(var v=0;v<seq.videoTracks.numTracks;v++){
       var cs=seq.videoTracks[v].clips;
       for(var n=0;n<cs.numItems;n++){
         var c=cs[n],master=c.projectItem;
         if(!master)continue;
         var path=master.getMediaPath();
         if(path!==old.fsName&&path!==fresh.fsName)continue;
         uses++;
         if(seq.sequenceID===s.sequenceID&&v===row[0]&&frame(c.start)===row[1]&&frame(c.end)===row[2]&&
            frame(c.inPoint)===0&&frame(c.outPoint)===row[2]-row[1])clip=c;
       }
     }
   }
   if(uses!==1||!clip)throw Error('检查剪辑点及引用 '+row[3]);
   if(clip.projectItem.getMediaPath()===fresh.fsName)continue;
   if(!clip.projectItem.canChangeMediaPath())throw Error('无法重连 '+row[3]);
   work.push([clip,old,fresh,row,clip.projectItem.name,clip.name]);
 }
 if(!work.length)return '已更新';
 save();var backup=File(dir+'棋盘块修订前.prproj');
 if(!backup.exists&&!project.copy(backup.fsName))throw Error('工程备份失败');
 var done=[];
 try{
   for(j=0;j<work.length;j++){
     var item=work[j],c=item[0],it=c.projectItem,row=item[3];done.push(item);
     it.changeMediaPath(item[2].fsName,true);
     if(it.getMediaPath()!==item[2].fsName||frame(it.getOutPoint(1))!==row[2]-row[1]||frame(c.end)!==row[2])throw Error('替换后时长不符 '+row[4]);
     it.name=row[4];if(item[5]===row[3])c.name=row[4];
   }
   s.setPlayerPosition(cursor);save();
 }catch(e){
   for(j=done.length-1;j>=0;j--){var item=done[j],c=item[0],it=c.projectItem;it.changeMediaPath(item[1].fsName,true);it.name=item[4];c.name=item[5];}
   s.setPlayerPosition(cursor);save();throw e;
 }
 return '已替换 '+work.length+' 个素材，播放头 '+frame(s.getPlayerPosition());
})()
