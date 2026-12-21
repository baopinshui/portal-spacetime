(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0],base="D:/传送门/剪辑/视频/";
 var start=26836,join=27236,end=27948;
 if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("工程或序列已变化");
 var names=["第二节_锥形奇点与局部展开","第二节_二维束缚测地线与门内临界像"];
 var old=[],media=[],items=[],oldBounds=[start,27088,27578],bounds=[start,join,end];
 for(var i=0;i<2;i++){
   old.push(File(base+names[i]+"_局部取下展开.mp4").fsName);
   media.push(File(base+names[i]+"_半透明慢演示.mp4"));
   if(!media[i].exists)throw Error("找不到素材 "+media[i].fsName);
 }
 function survey(){
   var clips=[],outside=[];
   for(var k=0;k<s.videoTracks.numTracks;k++){
     var track=s.videoTracks[k].clips;
     for(var j=0;j<track.numItems;j++){
       var c=track[j],a=c.start.ticks/T,b=c.end.ticks/T;
       if(a<end&&b>start){if(k!==0)throw Error("演示区另有视频");clips.push(c);}
       else outside.push([k,c.nodeId,a,b,c.inPoint.ticks,c.outPoint.ticks].join("/"));
     }
   }return {clips:clips,outside:outside.join("|")};
 }
 var prior=survey();
 if(prior.clips.length!==2)throw Error("当前演示区内容已更改");
 for(var i=0;i<2;i++){
   var c=prior.clips[i];
   if(c.projectItem.getMediaPath()!==old[i]||c.start.ticks/T!==oldBounds[i]||c.end.ticks/T!==oldBounds[i+1]||c.components.numItems!==2||c.inPoint.ticks/T!==0||c.getSpeed()!==1)throw Error("已有片段已更改");
   var found=p.rootItem.findItemsMatchingMediaPath(media[i].fsName,1);
   if(!found||!found.length){if(!p.importFiles([media[i].fsName],true,p.rootItem,false))throw Error("导入失败");found=p.rootItem.findItemsMatchingMediaPath(media[i].fsName,1);}
   if(!found||!found.length)throw Error("找不到导入项");items.push(found[0]);
 }
 for(var i=0;i<2;i++)v.overwriteClip(items[i],String(T*bounds[i]));
 var updated=survey();
 if(updated.clips.length!==2||updated.outside!==prior.outside)throw Error("需复查时间线");
 for(var i=0;i<2;i++){
   var c=updated.clips[i];if(c.projectItem.getMediaPath()!==media[i].fsName||c.start.ticks/T!==bounds[i]||c.end.ticks/T!==bounds[i+1]||c.inPoint.ticks/T!==0||c.outPoint.ticks/T!==bounds[i+1]-bounds[i])throw Error("新片段边界异常");
 }
 var result=p.save();if(result!==0&&result!==true)throw Error("保存失败");
 return "V1 26836-27236-27948 verified";
})();
