(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),dir='D:/传送门/剪辑/视频/';
 if(s.name!=='传送门'||T!==4233600000||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('工程或序列不符');
 var jobs=[[23639, 23786, "第二节_转向门框与收窄视场.mp4", "第二节_转向门框与光点入镜.mp4"], [23786, 24090, "第二节_颈部闭合零测地线.mp4", "第二节_孔边跟随闭合光路.mp4"], [24090, 24381, "第二节_门框多级像特写.mp4", "第二节_跟光绕回与多级像.mp4"], [24381, 24646, "第二节_恢复视场并接近边框.mp4", "第二节_平缓接近并绕入边框.mp4"], [24646, 24963, "第二节_内绕边框并回望B门蓝侧.mp4", "第二节_绕出边框并停看蓝侧.mp4"]];
 var edits=[];
 for(var k=0;k<jobs.length;k++){
   var j=jobs[k],old=File(dir+j[2]),dest=File(dir+j[3]),hits=0,item=null,clip=null;
   if(!dest.exists)throw Error('缺少 '+dest.fsName);
   for(var m=0;m<p.sequences.numSequences;m++){
     var seq=p.sequences[m];
     for(var t=0;t<seq.videoTracks.numTracks;t++){
       var clips=seq.videoTracks[t].clips;
       for(var n=0;n<clips.numItems;n++){
         var c=clips[n];if(!c.projectItem||c.projectItem.getMediaPath()!==old.fsName)continue;
         hits++;
         if(seq.sequenceID===s.sequenceID&&t===0&&Number(c.start.ticks)===j[0]*T&&Number(c.end.ticks)===j[1]*T&&Number(c.inPoint.ticks)===0){item=c.projectItem;clip=c;}
       }
     }
   }
   if(hits!==1||!item||!item.canChangeMediaPath())throw Error('素材或切点改变 '+j[2]);
   edits.push({clip:clip,item:item,dest:dest,old:old,j:j,itemName:item.name,clipName:clip.name});
 }
 var done=[];
 try{
   for(var i=0;i<edits.length;i++){
     var e=edits[i];
     e.item.changeMediaPath(e.dest.fsName,true);
     if(e.item.getMediaPath()!==e.dest.fsName)throw Error('替换失败');
     done.push(e);
     if(e.itemName===e.j[2])e.item.name=e.j[3];
     if(e.clipName===e.j[2])e.clip.name=e.j[3];
     if(Number(e.clip.start.ticks)!==e.j[0]*T||Number(e.clip.end.ticks)!==e.j[1]*T)throw Error('切点异常');
   }
   p.save();
 }catch(err){
   for(var h=done.length-1;h>=0;h--){var e=done[h];e.item.changeMediaPath(e.old.fsName,true);e.item.name=e.itemName;e.clip.name=e.clipName;}
   throw err;
 }
 return 'verified 5 revised clips';
})()
