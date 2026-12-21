(function(){
 var T=4233600000,start=109404,end=110695,root='D:/传送门/',p=app.project,s=p.activeSequence;
 var dest=File(root+'剪辑/传送门.prproj'),backup=File(root+'tmp/chapter-seven-dust-speed/before.prproj');
 var table=[[0, 109404, 110695, "第七节_尘埃共速推导绕方块.mp4"], [1, 109404, 110695, "第七节_尘埃出射速度推导_纯公式.mov"]];
 function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
 function at(tr,t){var clips=s.videoTracks[tr].clips;for(var j=0;j<clips.numItems;j++)if(clips[j].start.ticks/T===t)return clips[j];return null;}
 if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==dest.fsName||backup.exists)throw Error('工程或备份状态有变');
 var prev=at(0,108927);if(!prev||prev.end.ticks/T!==start||prev.projectItem.getMediaPath()!==File(root+'剪辑/视频/第七节_蓝色质点阵逐级加密为尘埃方块.mp4').fsName)throw Error('上一镜有变');
 for(var v=0;v<s.videoTracks.numTracks;v++){var tr=s.videoTracks[v];for(var i=0;i<tr.clips.numItems;i++){
  var c=tr.clips[i];if(c.start.ticks/T<end&&c.end.ticks/T>start)throw Error('目标区间已有画面 '+c.name);
 }}
 var items=[],placed=[],pos=s.getPlayerPosition().ticks;
 for(i=0;i<table.length;i++)if(!File(root+'剪辑/视频/'+table[i][3]).exists)throw Error('缺少素材 '+table[i][3]);
 save();if(!dest.copy(backup.fsName))throw Error('备份失败');
 for(i=0;i<table.length;i++){
  var row=table[i],f=File(root+'剪辑/视频/'+row[3]),m=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
  if(!m.length){p.importFiles([f.fsName],true,p.rootItem,false);m=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
  if(m.length!==1||Number(m[0].getInPoint(1).ticks)!==0||Number(m[0].getOutPoint(1).ticks)/T!==row[2]-row[1])throw Error('源时长 '+row[3]);
  items.push(m[0]);
 }
 try{
  for(i=0;i<table.length;i++){row=table[i];s.videoTracks[row[0]].overwriteClip(items[i],String(row[1]*T));
   c=at(row[0],row[1]);if(!c||c.projectItem.nodeId!==items[i].nodeId)throw Error('插入失败 '+row[3]);
   placed.push(c);if(c.end.ticks/T!==row[2])throw Error('末帧 '+row[3]);
  }s.setPlayerPosition(pos);save();
 }catch(err){for(i=placed.length-1;i>=0;i--)placed[i].remove(false,false);s.setPlayerPosition(pos);save();throw err;}
 return 'Installed '+start+' '+end;
})();
