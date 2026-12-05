(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),start=47089,end=47840;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||T!==4233600000)throw Error('工程或序列不符');
 var base=s.videoTracks[0],track=s.videoTracks[1],under=false;
 for(var j=0;j<base.clips.numItems;j++){
   var c=base.clips[j]; if(c.start.ticks/T===47094&&c.end.ticks/T===48357&&c.projectItem.getMediaPath()===File('D:/传送门/剪辑/视频/第四节_双门前运镜与持续升格.mp4').fsName)under=true;
 }
 if(!under)throw Error('底层镜头有变动');
 for(var j=0;j<track.clips.numItems;j++){var c=track.clips[j];if(c.start.ticks/T<end&&c.end.ticks/T>start)throw Error('V2区间有素材');}
 var f=File('D:/传送门/剪辑/视频/第四节_双门物理量标记与洛伦兹和乐.mov'),items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
 if(!items.length){p.importFiles([f.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
 if(!items.length)throw Error('导入失败');
 var placed=null;
 try{
   track.overwriteClip(items[0],String(start*T));
   for(var j=0;j<track.clips.numItems;j++){var clip=track.clips[j];if(clip.start.ticks/T===start&&clip.projectItem.nodeId===items[0].nodeId)placed=clip;}
   if(!placed||placed.end.ticks/T!==end||placed.inPoint.ticks/T!==0)throw Error('边界不符');
   if(!p.save())throw Error("保存失败");return [placed.start.ticks/T,placed.end.ticks/T,s.getPlayerPosition().ticks].join("|");
 }catch(e){if(placed)placed.remove(false,false);throw e;}
})();

