(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),base='D:/传送门/剪辑/视频/';
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName || s.name!=='传送门' || T!==4233600000)throw Error('工程或序列不符');
 var pairs=[[34251, 34600, '第三节_双门法向boost_低速快时', '第三节_双门法向boost_低速快时_025c', 0],
[34600, 34878, '第三节_B门停驻与A门前行', '第三节_B门停驻与A门前行_025c', 0],
[34600, 34618, '第三节_B门停驻_交叉叠化', '第三节_B门停驻_交叉叠化_025c', 1],
[34878, 35751, '第三节_跟随方块从B门飞出_平视', '第三节_跟随方块从B门飞出_平视_025c', 0]];
 var items=[];
 for(var i=0;i<pairs.length;i++){
  var row=pairs[i],clips=s.videoTracks[row[4]].clips,old=File(base+row[2]+'.mp4'),fresh=File(base+row[3]+'.mp4'),match=null;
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
