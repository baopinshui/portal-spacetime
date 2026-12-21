(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),dir='D:/传送门/剪辑/视频/';
 if(s.name!=='传送门'||T!==4233600000||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('工程或序列不符');
 var jobs=[
   [22458,22961,'第二节_全屏返回A侧与嵌入剖面.mp4','第二节_A侧嵌入与相机视锥.mp4'],
   [22961,23335,'第二节_同步穿门_完整回放.mp4','第二节_相机后方跟拍与门框来光.mp4']
 ];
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
 return 'verified 22458-22961-23335';
})()
