(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,a=57311,b=57834;
 var f=File('D:/传送门/剪辑/视频/第四节_门的手性切换与右后方共速跟拍.mp4'),project=File('D:/传送门/剪辑/传送门.prproj');
 if(!p||p.path!==project.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||!f.exists)throw Error('工程或素材不符');
 var tr=s.videoTracks[0],aligned=false;
 for(var j=0;j<s.videoTracks.numTracks;j++)for(var i=0;i<s.videoTracks[j].clips.numItems;i++){
  var c=s.videoTracks[j].clips[i],x=Number(c.start.ticks)/T,y=Number(c.end.ticks)/T;
  if(x<b&&y>a)throw Error('目标时段已有画面 '+c.name);
  if(j===0&&y===a&&c.projectItem.getMediaPath()===File('D:/传送门/剪辑/视频/第四节_侧视尺缩与0.95c共速悬停.mp4').fsName)aligned=true;
 }
 if(!aligned||!p.save()||!project.copy('D:/传送门/tmp/chirality-return-080/before.prproj'))throw Error('原工程检查失败');
 var items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
 if(!items.length){p.importFiles([f.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
 if(!items.length)throw Error('导入失败');
 var m=items[0];if(Number(m.getInPoint(1).ticks)!==0||Number(m.getOutPoint(1).ticks)!==(b-a)*T)throw Error('素材长度不符');
 tr.overwriteClip(m,String(a*T));
 for(var i=0;i<tr.clips.numItems;i++){var c=tr.clips[i];if(c.projectItem.nodeId===m.nodeId&&Number(c.start.ticks)===a*T&&Number(c.end.ticks)===b*T){s.setPlayerPosition(String(a*T));if(!p.save())throw Error('保存失败');return 'installed '+a+' '+b;}}
 throw Error('片段位置核对失败');
})()




