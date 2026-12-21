(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),start=40214,end=41537;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||T!==4233600000)throw Error('工程或序列不符');
 var base=s.videoTracks[0],track=s.videoTracks[1],under=false;
 for(var j=0;j<base.clips.numItems;j++){
   var c=base.clips[j]; if(c.start.ticks/T<=start&&c.end.ticks/T>=end&&c.projectItem.getMediaPath()===File('D:/传送门/剪辑/视频/第四节_双门四钟_绕钟穿门与后拉.mp4').fsName)under=true;
 }
 if(!under)throw Error('底层镜头有变动');
 for(var j=0;j<track.clips.numItems;j++){var c=track.clips[j];if(c.start.ticks/T<end&&c.end.ticks/T>start)throw Error('V2区间有素材');}
 var f=File('D:/传送门/剪辑/视频/第四节_四钟时间等式与问号.mov'),items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
 if(!items.length){p.importFiles([f.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
 if(!items.length)throw Error('导入失败');
 var placed=null;
 try{
   track.overwriteClip(items[0],String(start*T));
   for(var j=0;j<track.clips.numItems;j++){var clip=track.clips[j];if(clip.start.ticks/T===start&&clip.projectItem.nodeId===items[0].nodeId)placed=clip;}
   if(!placed||placed.end.ticks/T!==end||placed.inPoint.ticks/T!==0)throw Error('边界不符');
   return p.save();
 }catch(e){if(placed)placed.remove(false,false);throw e;}
})();
