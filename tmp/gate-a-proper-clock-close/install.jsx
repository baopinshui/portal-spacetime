(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),base='D:/传送门/剪辑/视频/',ref=File(base+'第四节_和乐与纸面滑孔_对照续镜.mp4');
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||T!==4233600000)throw Error('序列变动');
 var clips=s.videoTracks[0].clips,joined=false;
 for(var i=0;i<clips.numItems;i++){
   var c=clips[i];if(c.start.ticks/T===50917&&c.end.ticks/T===51525&&c.projectItem.getMediaPath()===ref.fsName)joined=true;
 }
 if(!joined)throw Error('上镜剪辑点或素材变动');
 var edits=[[0,51525,51928,'第四节_A门近景与两侧固有时钟.mp4'],[1,51525,51592,'第四节_A门全屏入场明暗衔接.mov']];
 for(var i=0;i<edits.length;i++){
   var row=edits[i],tr=s.videoTracks[row[0]],file=File(base+row[3]);
   for(var j=0;j<tr.clips.numItems;j++){
     var c=tr.clips[j];if(c.start.ticks/T<row[2]&&c.end.ticks/T>row[1])throw Error('目标轨道已有剪辑');
   }
   if(!file.exists)throw Error('缺少素材');
   var arr=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
   if(!arr.length){p.importFiles([file.fsName],true,p.rootItem,false);arr=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
   if(!arr.length)throw Error('导入失败');
   var m=arr[0];if((m.getOutPoint(1).ticks-m.getInPoint(1).ticks)/T!==row[2]-row[1])throw Error('源长度不符');
   row.push(m);
 }
 var placed=[];
 try{
  for(var i=0;i<edits.length;i++){
    var row=edits[i],tr=s.videoTracks[row[0]],match=null;
    tr.overwriteClip(row[4],String(row[1]*T));
    for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];if(c.start.ticks/T===row[1]&&c.projectItem.nodeId===row[4].nodeId)match=c;}
    if(!match)throw Error('未找到插入片段');placed.push(match);
    if(match.end.ticks/T!==row[2]||match.inPoint.ticks/T!==0)throw Error('边界有误');
  }
  if(!p.save())throw Error('保存失败');
  return [placed[0].start.ticks/T,placed[0].end.ticks/T,placed[1].start.ticks/T,placed[1].end.ticks/T].join('|');
 }catch(e){for(var i=placed.length-1;i>=0;i--)placed[i].remove(false,false);throw e;}
})()
