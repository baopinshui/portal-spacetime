(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,project=File('D:/传送门/剪辑/传送门.prproj');
 var folder='D:/传送门/剪辑/视频/',starts=[59011,59360,59651],names=['第四节_撤出回望与经典扫门装置','第四节_旋门扫过方块的三种虚影'];
 if(!p||p.path!==project.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('活动工程不符');
 var first=starts[0],end=starts[2],v1=s.videoTracks[0],aligned=false;
 for(var h=0;h<s.videoTracks.numTracks;h++){
  var clips=s.videoTracks[h].clips;
  for(var i=0;i<clips.numItems;i++){
   var clip=clips[i],a=Number(clip.start.ticks)/T,b=Number(clip.end.ticks)/T;
   if(a<end&&b>first)throw Error('目标时段已有画面 '+clip.name);
   if(h===0&&b===first&&clip.projectItem.getMediaPath()===File(folder+'第四节_前视与拼接滚转.mp4').fsName)aligned=true;
  }
 }
 var files=[],media=[];
 for(var i=0;i<names.length;i++){files.push(File(folder+names[i]+'.mp4'));if(!files[i].exists)throw Error('找不到 '+names[i]);}
 if(!aligned||!p.save()||!project.copy('D:/传送门/tmp/classic-sweep-question/before.prproj'))throw Error('衔接或备份失败');
 var original=s.getPlayerPosition().ticks;
 try{
  for(var j=0;j<files.length;j++){
   var path=files[j].fsName,items=p.rootItem.findItemsMatchingMediaPath(path,1);
   if(!items.length){p.importFiles([path],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(path,1);}
   if(!items.length||Number(items[0].getInPoint(1).ticks)!==0||Number(items[0].getOutPoint(1).ticks)!==(starts[j+1]-starts[j])*T)throw Error('素材长度不符 '+names[j]);
   media.push(items[0]);
  }
  for(var j=0;j<media.length;j++){
   v1.overwriteClip(media[j],String(starts[j]*T));var found=false;
   for(var i=0;i<v1.clips.numItems;i++){var c=v1.clips[i];if(c.projectItem.nodeId===media[j].nodeId&&Number(c.start.ticks)===starts[j]*T&&Number(c.end.ticks)===starts[j+1]*T)found=true;}
   if(!found)throw Error('剪辑点不符 '+names[j]);
  }
  s.setPlayerPosition(String(first*T));if(!p.save())throw Error('保存失败');
 }catch(e){
  for(var i=v1.clips.numItems-1;i>=0;i--){var c=v1.clips[i];for(var j=0;j<media.length;j++)if(c.projectItem.nodeId===media[j].nodeId&&Number(c.start.ticks)===starts[j]*T){c.remove(false,false);break;}}
  s.setPlayerPosition(original);p.save();throw e;
 }
 return 'INSTALLED '+starts.join(' / ');
})();
