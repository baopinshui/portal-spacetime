(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,root='D:/传送门/',media=root+'剪辑/视频/';
 var pr=File(root+'剪辑/传送门.prproj'),backup=File(root+'tmp/chapter-seven-dust-even/before.prproj');
 var bounds=[110695,111141,111217,111663],oldBounds=[110695,111371,111500,111663];
 var names=['第七节_翻转门扫过尘埃_两例对照.mp4','第七节_尘埃倒带与滚转预位_两例对照.mp4','第七节_滚转门尘埃螺旋出射_两例对照.mp4'];
 var oldNames=['第七节_A门从右上扫过尘埃共速出射.mp4','第七节_翻转尘埃倒带至滚转预位.mp4','第七节_尘埃法向入射滚转门与螺旋出射.mp4'];
 if(!s||s.name!=='传送门'||p.path!==pr.fsName||Number(s.timebase)!==T||backup.exists)throw Error('工程或序列有变');
 var tr=s.videoTracks[0],at=s.getPlayerPosition().ticks,oldItems=[],items=[],found=0;
 function save(){var ok=p.save();if(ok!==0&&ok!==true)throw Error('保存失败');}
 function clipAt(n){for(var i=0;i<tr.clips.numItems;i++)if(tr.clips[i].start.ticks/T===n)return tr.clips[i];return null;}
 function timeAt(n){var t=new Time();t.ticks=String(n*T);return t;}
 function path(c){return c.projectItem?c.projectItem.getMediaPath():'';}
 function test(bounds,files){
   for(var j=0;j<3;j++){var c=clipAt(bounds[j]),expectedOut=files===oldNames&&j===0?743:bounds[j+1]-bounds[j];
     if(!c||c.end.ticks/T!==bounds[j+1]||c.inPoint.ticks/T!==0||c.outPoint.ticks/T!==expectedOut||path(c)!==File(media+files[j]).fsName)throw Error('剪点不符 '+files[j]);}
 }
 test(oldBounds,oldNames);
 for(var i=0;i<tr.clips.numItems;i++){var c=tr.clips[i];if(c.end.ticks/T>bounds[0]&&c.start.ticks/T<bounds[3])found++;}
 if(found!==3)throw Error('区间内剪辑数有变');
 for(var j=0;j<3;j++){oldItems.push(clipAt(oldBounds[j]).projectItem);if(!File(media+names[j]).exists)throw Error('成片未就绪');}
 save();if(!pr.copy(backup.fsName))throw Error('备份失败');
 for(var j=0;j<3;j++){
   var f=File(media+names[j]),matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
   if(!matches.length){p.importFiles([f.fsName],true,p.rootItem,false);matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
   if(matches.length!==1||matches[0].getInPoint(1).ticks/T!==0||matches[0].getOutPoint(1).ticks/T!==bounds[j+1]-bounds[j])throw Error('导入时长有变');
   items.push(matches[0]);
 }
 try{
   for(var j=0;j<3;j++)tr.overwriteClip(items[j],String(bounds[j]*T));
   test(bounds,names);s.setPlayerPosition(at);save();
 }catch(e){
   for(var j=0;j<3;j++){
     tr.overwriteClip(oldItems[j],String(oldBounds[j]*T));
     clipAt(oldBounds[j]).end=timeAt(oldBounds[j+1]);
   }
   test(oldBounds,oldNames);s.setPlayerPosition(at);save();throw e;
 }
 return 'V1 '+bounds.join(' / ')+'; playhead '+s.getPlayerPosition().ticks/T;
})()
