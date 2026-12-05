(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),dir='D:/传送门/剪辑/视频/';
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||T!==4233600000)throw Error('序列不符');
 var specs=[
 [49946,50917,'第四节_和乐与纸面滑孔_连续运镜分屏滑入','第四节_双门分屏滑入_恢复频移'],
 [50917,51525,'第四节_和乐与纸面滑孔_对照续镜','第四节_双门与纸面性质对照_频移'],
 [51525,51928,'第四节_A门近景与两侧固有时钟','第四节_A门双钟_频移与连续环绕']];
 var tr=s.videoTracks[0],updates=[],cut=51928,end=52696;
 for(var i=0;i<specs.length;i++){
  var r=specs[i],old=File(dir+r[2]+'.mp4'),newfile=File(dir+r[3]+'.mp4'),match=null,count=0;
  for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];
   if(c.start.ticks/T<end&&c.end.ticks/T>cut)throw Error('续镜位置已占用');
   if(c.projectItem.getMediaPath()===old.fsName){count++;if(c.start.ticks/T===r[0]&&c.end.ticks/T===r[1]&&c.inPoint.ticks/T===0)match=c;}
  }
  if(count!==1||!match||!newfile.exists||!match.projectItem.canChangeMediaPath())throw Error('原片或目标素材有变动');
  updates.push({c:match,it:match.projectItem,old:old,f:newfile,name:match.projectItem.name,r:r});
 }
 var f=File(dir+'第四节_A门双钟_持续环绕.mp4');if(!f.exists)throw Error('缺少续镜');
 var items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
 if(!items.length){p.importFiles([f.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
 if(!items.length)throw Error('导入失败');
 var m=items[0],placed=null;
 if((m.getOutPoint(1).ticks-m.getInPoint(1).ticks)/T!==end-cut)throw Error('续镜时长不符');
 try{
  for(var i=0;i<updates.length;i++){var e=updates[i];e.it.changeMediaPath(e.f.fsName,true);
   if(e.it.getMediaPath()!==e.f.fsName||e.c.start.ticks/T!==e.r[0]||e.c.end.ticks/T!==e.r[1])throw Error('重新链接核对失败');
   e.it.name=e.r[3];
  }
  tr.overwriteClip(m,String(cut*T));
  for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];if(c.start.ticks/T===cut&&c.projectItem.nodeId===m.nodeId)placed=c;}
  if(!placed||placed.end.ticks/T!==end)throw Error('续镜出入点不符');
  if(!p.save())throw Error('工程保存失败');
  return [updates.length,placed.start.ticks/T,placed.end.ticks/T,s.getPlayerPosition().ticks].join('|');
 }catch(err){if(placed)placed.remove(false,false);
  for(var i=updates.length-1;i>=0;i--){var e=updates[i];if(e.it.getMediaPath()===e.f.fsName){e.it.changeMediaPath(e.old.fsName,true);e.it.name=e.name;}}
  throw err;
 }
})()
