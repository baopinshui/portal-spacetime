(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,begin=108927,end=109404,root='D:/传送门/',work=root+'tmp/chapter-seven-dust-lattice/';
 var project=File(root+'剪辑/传送门.prproj'),backup=File(work+'before.prproj'),media=File(root+'剪辑/视频/第七节_蓝色质点阵逐级加密为尘埃方块.mp4'),prior=File(root+'剪辑/视频/第七节_承接回撤并半圈环绕A门.mp4');
 if(!s||s.name!=='传送门'||p.path!==project.fsName||Number(s.timebase)!==T||!media.exists||backup.exists)throw Error('工程、素材或备份状态有变');
 var track=s.videoTracks[0],play=s.getPlayerPosition().ticks,joined=false;
 for(var v=0;v<s.videoTracks.numTracks;v++){var clips=s.videoTracks[v].clips;for(var i=0;i<clips.numItems;i++){
   var c=clips[i],a=c.start.ticks/T,b=c.end.ticks/T;
   if(a<end&&b>begin)throw Error('目标时间段已被占用 '+c.name);
   if(v===0&&a===108571&&b===begin&&c.projectItem&&c.projectItem.getMediaPath()===prior.fsName)joined=true;
 }}
 if(!joined)throw Error('上一镜的接点有变');
 function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
 save();if(!project.copy(backup.fsName))throw Error('备份失败');
 var items=p.rootItem.findItemsMatchingMediaPath(media.fsName,1);
 if(!items.length){p.importFiles([media.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(media.fsName,1);}
 if(items.length!==1||items[0].getInPoint(1).ticks/T!==0||items[0].getOutPoint(1).ticks/T!==end-begin) throw Error('源时长不符');
 var inserted=null;
 try{
   track.overwriteClip(items[0],String(begin*T));
   for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];if(c.start.ticks/T===begin&&c.projectItem.nodeId===items[0].nodeId){inserted=c;break;}}
   if(!inserted||inserted.end.ticks/T!==end||inserted.inPoint.ticks/T!==0||inserted.outPoint.ticks/T!==end-begin)throw Error('剪点不符');
   s.setPlayerPosition(play);save();
 }catch(err){if(inserted)inserted.remove(false,false);s.setPlayerPosition(play);throw err;}
 return 'V1 '+begin+'..'+end+', playhead '+play/T;
})()
