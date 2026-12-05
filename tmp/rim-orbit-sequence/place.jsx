(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),dir='D:/传送门/剪辑/视频/';
 if(s.name!=='传送门'||T!==4233600000||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('工程或序列不符');
 var jobs=[[23335, 23639, "第二节_从B侧返回柱面中点"], [23639, 23786, "第二节_转向门框与收窄视场"], [23786, 24090, "第二节_颈部闭合零测地线"], [24090, 24381, "第二节_门框多级像特写"], [24381, 24646, "第二节_恢复视场并接近边框"], [24646, 24963, "第二节_内绕边框并回望B门蓝侧"]],track=s.videoTracks[0],previous=File(dir+'第二节_平稳跟拍与慢速穿门.mp4').fsName;
 var matched=false,ready=[];
 for(var k=0;k<jobs.length;k++){
   var j=jobs[k],src=File(dir+j[2]+'.mp4');if(!src.exists)throw Error('缺少素材 '+j[2]);
   for(var i=0;i<track.clips.numItems;i++){
     var c=track.clips[i],a=Number(c.start.ticks)/T,b=Number(c.end.ticks)/T;
     if(b===23335 && c.projectItem.getMediaPath()===previous)matched=true;
     if(a<j[1]&&b>j[0]){
       if(a===j[0] && b===j[1] && c.projectItem.getMediaPath()===src.fsName && Number(c.inPoint.ticks)===0) ready[k]=true;
       else throw Error('区间已有画面 '+a+'-'+b);
     }
   }
 }
 if(!matched)throw Error('前一镜头已移动');
 for(var k=0;k<jobs.length;k++){
   if(ready[k])continue;
   var j=jobs[k],src=File(dir+j[2]+'.mp4'),items=p.rootItem.findItemsMatchingMediaPath(src.fsName,1);
   if(!items||!items.length){p.importFiles([src.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(src.fsName,1);}
   if(!items||!items.length)throw Error('导入失败 '+j[2]);
   track.overwriteClip(items[0],String(j[0]*T));var found=false;
   for(var i=0;i<track.clips.numItems;i++){
     var c=track.clips[i];if(c.projectItem.getMediaPath()===src.fsName && Number(c.start.ticks)===j[0]*T && Number(c.end.ticks)===j[1]*T && Number(c.inPoint.ticks)===0)found=true;
   }
   if(!found)throw Error('切点不符 '+j[2]);
 }
 p.save();return 'verified 6 clips 23335-24963';
})()