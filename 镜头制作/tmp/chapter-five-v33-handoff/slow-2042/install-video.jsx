(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,pr=File('D:/传送门/剪辑/传送门.prproj');
 var wd='D:/传送门/tmp/chapter-five-v33-handoff/slow-2042/',base='D:/传送门/剪辑/视频/';
 if(!s||s.name!=='传送门'||p.path!==pr.fsName||Number(s.timebase)!==T)throw Error('工程或序列有变');
 var f=File(base+'第五节_双门俯视下降合镜与升格_20分17秒起升格.mp4');
 var old=File(base+'第五节_双门俯视下降合镜与升格_到位后半圈_A轴右移.mp4');
 if(!f.exists)throw Error('素材未就绪');
 var tr=s.videoTracks[0],t0=72564,end=74529,prior=null;
 for(var i=0;i<tr.clips.numItems;i++){
  var c=tr.clips[i];
  if(c.start.ticks/T<end&&c.end.ticks/T>t0){
   if(prior||c.start.ticks/T!==t0||c.end.ticks/T!==73094||c.inPoint.ticks/T!==0||c.projectItem.getMediaPath()!==old.fsName)throw Error('V1 区间已变化');
   prior=c.projectItem;
  }
 }
 if(!prior)throw Error('旧剪辑缺失');
 function save(){var v=p.save();if(v!==0&&v!==true)throw Error('保存失败');}
 var bak=File(wd+'before-video.prproj');if(bak.exists)throw Error('已存在备份');
 save();if(!pr.copy(bak.fsName))throw Error('备份失败');
 var pos=s.getPlayerPosition().ticks;
 var found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
 if(!found.length){p.importFiles([f.fsName],true,p.rootItem,false);found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
 if(found.length!==1||Number(found[0].getOutPoint(1).ticks)/T!==end-t0)throw Error('素材帧数不符');
 tr.overwriteClip(found[0],String(t0*T));
 var placed=null;for(var i=0;i<tr.clips.numItems;i++){var c=tr.clips[i];if(c.start.ticks/T===t0)placed=c;}
 if(!placed||placed.projectItem.nodeId!==found[0].nodeId||placed.end.ticks/T!==end||placed.inPoint.ticks/T!==0||placed.outPoint.ticks/T!==end-t0)throw Error('更新剪辑后未通过核对');
 s.setPlayerPosition(pos);save();return 'INSTALLED '+placed.start.ticks/T+' '+placed.end.ticks/T;
})();
