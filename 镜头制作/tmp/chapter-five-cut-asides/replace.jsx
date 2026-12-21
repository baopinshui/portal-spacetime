(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,base='D:/传送门/剪辑/视频/',wd='D:/传送门/tmp/chapter-five-cut-asides/';
 var project=File('D:/传送门/剪辑/传送门.prproj'),back=File(wd+'before.prproj');
 var desk=File(base+'第五节_双门随绿板桌面从右侧推入.mp4'), slow=File(base+'第五节_非惯性双门升格续至物理图像句末.mp4');
 if(!s || s.name!=='传送门' || Number(s.timebase)!==T || p.path!==project.fsName || !slow.exists)throw Error('项目或素材不符');
 var start=74529,end=74965,track=s.videoTracks[0],old=null,prior=false;
 for(var n=0;n<s.videoTracks.numTracks;n++){
  var tr=s.videoTracks[n];for(var j=0;j<tr.clips.numItems;j++){
   var c=tr.clips[j],a=c.start.ticks/T,b=c.end.ticks/T;
   if(n===0&&a===72564&&b===start&&c.projectItem.getMediaPath()===File(base+'第五节_双门俯视下降合镜与升格_20分17秒起升格.mp4').fsName)prior=true;
   if(a>=end||b<=start)continue;
   if(n===0&&a===start&&b===74765&&c.projectItem.getMediaPath()===desk.fsName&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===236)old=c.projectItem;
   else throw Error('重叠片段有变 '+c.name);
  }
 }
 if(!prior||!old||back.exists)throw Error('进场镜头有变');
 function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
 save();if(!project.copy(back.fsName))throw Error('备份失败');
 var pos=s.getPlayerPosition().ticks;
 var found=p.rootItem.findItemsMatchingMediaPath(slow.fsName,1);
 if(!found.length){p.importFiles([slow.fsName],true,p.rootItem,false);found=p.rootItem.findItemsMatchingMediaPath(slow.fsName,1);}
 if(found.length!==1||found[0].getOutPoint(1).ticks/T!==436)throw Error('帧数不符');
 var made=null;
 try{
  track.overwriteClip(found[0],String(start*T));
  for(var j=0;j<track.clips.numItems;j++){var c=track.clips[j];if(c.start.ticks/T===start&&c.projectItem.nodeId===found[0].nodeId)made=c;}
  if(!made||made.end.ticks/T!==end||made.outPoint.ticks/T!==436||made.inPoint.ticks/T!==0)throw Error('落点不符');
  s.setPlayerPosition(pos);save();
 }catch(e){
  if(made){made.remove(false,false);track.overwriteClip(old,String(start*T));}
  s.setPlayerPosition(pos);save();throw e;
 }
 return 'SLOW '+start+'..'+end;
})();
