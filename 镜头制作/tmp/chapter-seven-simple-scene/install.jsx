(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,begin=108571,end=108927,previous=108367,prevEnd=108604,root='D:/传送门/',w=root+'tmp/chapter-seven-simple-scene/';
 var project=File(root+'剪辑/传送门.prproj'),backup=File(w+'before.prproj'),media=File(root+'剪辑/视频/第七节_门前过渡到尘埃计算场景.mp4');
 if(!s||s.name!=='传送门'||p.path!==project.fsName||s.timebase/T!==1||!media.exists||backup.exists)throw Error('工程或素材状态有变');
 var track=s.videoTracks[0],prior=null,play=s.getPlayerPosition().ticks;
 function at(n){for(var j=0;j<track.clips.numItems;j++)if(track.clips[j].start.ticks/T===n)return track.clips[j];return null;}
 function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
 for(var v=0;v<s.videoTracks.numTracks;v++) {var clips=s.videoTracks[v].clips;for(var i=0;i<clips.numItems;i++){var c=clips[i];if(c.start.ticks/T>=end||c.end.ticks/T<=begin)continue;
  if(v===0&&c.start.ticks/T===previous&&c.end.ticks/T===prevEnd&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===prevEnd-previous&&c.getSpeed()===1&&c.projectItem.getMediaPath()===File(root+'剪辑/视频/第七节_飞远后回望门面_棱锥碎屑.mp4').fsName){prior=c;}else throw Error('本句有其他画面 '+c.name);
 }}
 if(!prior)throw Error('上一镜剪点有变');save();if(!project.copy(backup.fsName))throw Error('备份失败');
 var list=p.rootItem.findItemsMatchingMediaPath(media.fsName,1);if(!list.length){p.importFiles([media.fsName],true,p.rootItem,false);list=p.rootItem.findItemsMatchingMediaPath(media.fsName,1);}
 if(list.length!==1||list[0].getInPoint(1).ticks/T!==0||list[0].getOutPoint(1).ticks/T!==end-begin)throw Error('源时长有误');
 try{
 track.overwriteClip(list[0],String(begin*T));var inserted=at(begin),before=at(previous);
 if(!before||before.end.ticks/T!==begin||before.outPoint.ticks/T!==begin-previous||!inserted||inserted.projectItem.nodeId!==list[0].nodeId||inserted.end.ticks/T!==end)throw Error('剪点检查失败');
 s.setPlayerPosition(play);save();
 }catch(err){
 var inserted=at(begin);if(inserted&&inserted.projectItem.nodeId===list[0].nodeId)inserted.remove(false,false);
 var c=at(previous);if(c&&c.end.ticks/T===begin){var t=new Time();t.ticks=String(prevEnd*T);c.end=t;}
 s.setPlayerPosition(play);throw err;
 }
 return 'V1 '+begin+'..'+end+' player '+play/T;
})()
