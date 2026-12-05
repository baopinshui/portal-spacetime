(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),base='D:/传送门/剪辑/视频/';
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName || s.name!=='传送门' || T!==4233600000)throw Error('工程或序列不符');
 var pairs=[
  [33934,34251,'第三节_纸面退出与共面双门','第三节_纸面退出与共面双门_净景'],
  [34251,34600,'第三节_共面双门同步boost','第三节_双门法向boost_频移与亮度']
 ];
 var items=[],clips=s.videoTracks[0].clips;
 for(var i=0;i<pairs.length;i++){
  var row=pairs[i],old=File(base+row[2]+'.mp4'),fresh=File(base+row[3]+'.mp4'),match=null;
  for(var j=0;j<clips.numItems;j++){
   var c=clips[j];
   if(c.start.ticks/T===row[0] && c.end.ticks/T===row[1] && c.projectItem.getMediaPath()===old.fsName)match=c;
  }
  if(!fresh.exists||!match||!match.projectItem.canChangeMediaPath())throw Error('原片段或目标素材不符 '+i);
  items.push({clip:match,item:match.projectItem,old:old,fresh:fresh,name:match.projectItem.name});
 }
 try{
  for(var i=0;i<items.length;i++){
   var e=items[i];e.item.changeMediaPath(e.fresh.fsName,true);
   if(e.item.getMediaPath()!==e.fresh.fsName||e.clip.end.ticks/T!==pairs[i][1])throw Error('链接检查失败');
   e.item.name=pairs[i][3];
  }
  return p.save();
 }catch(error){
  for(var i=0;i<items.length;i++){var e=items[i];if(e.item.getMediaPath()===e.fresh.fsName){e.item.changeMediaPath(e.old.fsName,true);e.item.name=e.name;}}
  throw error;
 }
})();
