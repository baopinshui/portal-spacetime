(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),a=20604,b=21490,track=s.videoTracks[0];
 var base="D:/传送门/剪辑/视频/";
 var src=File(base+"第二节_双机位两次穿门与合屏.mp4");
 var prev=File(base+"绿板署名/第二节_双门归位与默认场景闪切_斜视.mp4");
 if(!src.exists||p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("工程或文件不符");
 var matched=false;
 for(var i=0;i<track.clips.numItems;i++){
   var c=track.clips[i],start=Number(c.start.ticks)/T,end=Number(c.end.ticks)/T;
   if(start<b && end>a)throw Error("插入区间已有画面");
   if(end===a && c.projectItem.getMediaPath()===prev.fsName)matched=true;
 }
 if(!matched)throw Error("前一镜头已移动");
 var found=p.rootItem.findItemsMatchingMediaPath(src.fsName,1);
 if(!found||!found.length){if(!p.importFiles([src.fsName],true,p.rootItem,false))throw Error("导入失败");found=p.rootItem.findItemsMatchingMediaPath(src.fsName,1);}
 track.overwriteClip(found[0],String(a*T));
 for(var j=0;j<track.clips.numItems;j++){
   var c=track.clips[j];if(c.projectItem.getMediaPath()===src.fsName && c.start.ticks/T===a && c.end.ticks/T===b && c.inPoint.ticks/T===0){var st=p.save();if(st===0||st===true)return "verified 20604-21490";}
 }
 throw Error("写入后验证失败");
})();


