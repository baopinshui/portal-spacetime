(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,folder='D:/传送门/tmp/chapter-five-acceleration/';
 var project=File('D:/传送门/剪辑/传送门.prproj'),bak=File(folder+'before-shots.prproj'),base='D:/传送门/剪辑/视频/';
 if(!s||p.path!==project.fsName||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('工程或序列有变');
 function time(n){var t=new Time();t.ticks=String(Math.round(n*T));return t;}
 function save(){var a=p.save();if(a!==0&&a!==true)throw Error('工程保存失败');}
 var start=73048,end=74529,video=s.videoTracks[0],over=s.videoTracks[1],aligned=false;
 for(var i=0;i<video.clips.numItems;i++){var c=video.clips[i];if(c.start.ticks/T===72564&&c.end.ticks/T===end&&c.projectItem.getMediaPath()===File(base+'第五节_双门俯视下降合镜与升格_20分17秒起升格.mp4').fsName)aligned=true;}
 if(!aligned)throw Error('升格镜头位置已变化');
 for(var i=0;i<over.clips.numItems;i++){var c=over.clips[i];if(c.start.ticks/T<end+2&&c.end.ticks/T>start)throw Error('公式轨道已有内容');}
 var listFile=File(folder+'clips.json');listFile.encoding='UTF-8';listFile.open('r');var rows=eval('('+listFile.read()+')');listFile.close();
 var updates=[];
 for(var j=0;j<rows.length;j++){
  var row=rows[j],old=File(base+row[2]+'.mp4'),fresh=File(base+row[3]+'.mp4'),uses=0,match=null;
  if(!fresh.exists)throw Error('缺少 '+row[3]);
  for(var q=0;q<p.sequences.numSequences;q++){var seq=p.sequences[q];for(var k=0;k<seq.videoTracks.numTracks;k++){var tr=seq.videoTracks[k];for(var i=0;i<tr.clips.numItems;i++){
   var c=tr.clips[i];if(!c.projectItem||c.projectItem.getMediaPath()!==old.fsName)continue;
   uses++;if(seq.sequenceID===s.sequenceID&&k===0&&c.start.ticks/T===row[0]&&c.end.ticks/T===row[1]&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===row[1]-row[0])match=c;
  }}}
  if(uses!==1||!match||!match.projectItem.canChangeMediaPath())throw Error('原素材或剪辑点发生变化 '+row[2]);
  updates.push([match,old,fresh,row[1]-row[0]]);
 }
 var png=File(base+'第五节_非惯性门完整度规.png');if(!png.exists||bak.exists)throw Error('公式或备份状态有变');
 var pos=s.getPlayerPosition().ticks,done=[],overlay=null;
 save();if(!project.copy(bak.fsName))throw Error('备份失败');
 try{
  var found=p.rootItem.findItemsMatchingMediaPath(png.fsName,1);
  if(!found.length){p.importFiles([png.fsName],true,p.rootItem,false);found=p.rootItem.findItemsMatchingMediaPath(png.fsName,1);}
  if(found.length!==1)throw Error('无法找到公式素材');
  var material=found[0],initial=Number(material.getInPoint(1).ticks)/T;
  material.setOutPoint(time(initial+end-start).seconds,1);
  if(Math.abs((Number(material.getOutPoint(1).ticks)-Number(material.getInPoint(1).ticks))/T-(end-start))>3)throw Error('公式长度不符');
  for(var j=0;j<updates.length;j++){var a=updates[j],it=a[0].projectItem;it.changeMediaPath(a[2].fsName,true);
   if(it.getMediaPath()!==a[2].fsName)throw Error('素材重连失败');done.push(a);
   if(it.getOutPoint(1).ticks/T!==a[3])throw Error('新素材时长不符');
  }
  over.overwriteClip(material,time(start).ticks);
  for(var i=0;i<over.clips.numItems;i++){var c=over.clips[i];if(c.start.ticks/T===start&&c.projectItem.nodeId===material.nodeId)overlay=c;}
  if(!overlay)throw Error('缺少公式层');if(overlay.end.ticks/T!==end)overlay.end=time(end);
  if(overlay.end.ticks/T!==end)throw Error('公式结束时间不符');
  var op=null;for(var k=0;k<overlay.components.numItems;k++){var e=overlay.components[k];if(e.matchName==='AE.ADBE Opacity'||e.displayName==='不透明度'||e.displayName==='Opacity')op=e.properties[0];}
  var keys=[[0,0],[4,6],[10,50],[16,94],[20,100],[1456,100],[1461,94],[1468,50],[1475,6],[1480,0]],offset=Number(overlay.inPoint.ticks)/T;
  op.setTimeVarying(true);
  for(var j=0;j<keys.length;j++){var key=keys[j],t=time(offset+key[0]);op.addKey(t);op.setValueAtKey(t,key[1],j===keys.length-1);}
  for(var j=0;j<keys.length;j++){var key=keys[j];if(Math.abs(op.getValueAtTime(time(offset+key[0]))-key[1])>.03)throw Error('淡入淡出关键帧异常');}
  s.setPlayerPosition(pos);save();
 }catch(err){
  if(overlay)overlay.remove(false,false);
  for(var j=done.length-1;j>=0;j--)done[j][0].projectItem.changeMediaPath(done[j][1].fsName,true);
  s.setPlayerPosition(pos);save();throw err;
 }
 return 'UPDATED '+done.length+' clips and V2 '+overlay.start.ticks/T+' '+overlay.end.ticks/T;
})();
