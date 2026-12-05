(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),track=s.videoTracks[0],base="D:/传送门/剪辑/视频/绿板署名/";
 var edges=[17849,18225,18614,18898,19215,19506,20009];
 var old=["第二节_对照入口半径R","第二节_门缘半厚度a_近景","第二节_两层间隔的一半h","第二节_纸面连接圆半径h","第二节_穿门固有长度πh"],items=[],fresh=[],done=[];
 if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName || s.name!=="传送门" || T!==4233600000)throw Error("工程或序列已变");
 for(var i=0;i<6;i++){
   fresh[i]=File(base+(i===5?"第二节_双门与R_a_h滑条":old[i]+"_顺滑运镜")+".mp4");
   if(!fresh[i].exists)throw Error(fresh[i].fsName);
 }
 for(var j=0;j<track.clips.numItems;j++){
   var c=track.clips[j],a=c.start.ticks/T,b=c.end.ticks/T;
   if(a>=edges[6]||b<=edges[0])continue;
   var ok=false;
   for(var i=0;i<5;i++)if(a===edges[i]&&b===edges[i+1]&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===b-a&&c.getSpeed()===1&&c.projectItem.getMediaPath()===File(base+old[i]+".mp4").fsName&&c.projectItem.canChangeMediaPath()){items[i]=c.projectItem;ok=true;}
   if(!ok)throw Error("此区间已有其他剪辑");
 }
 for(var i=0;i<5;i++)if(!items[i])throw Error("未找到原片段 "+i);
 var last=fresh[5].fsName,found=p.rootItem.findItemsMatchingMediaPath(last,1);
 if(!found||!found.length){if(!p.importFiles([last],true,p.rootItem,false))throw Error("新素材导入失败");found=p.rootItem.findItemsMatchingMediaPath(last,1);}
 try{
  for(var i=0;i<5;i++){
    items[i].changeMediaPath(fresh[i].fsName,true);
    if(items[i].getMediaPath()!==fresh[i].fsName)throw Error("重连失败 "+i);
    done.push(i);
  }
  track.overwriteClip(found[0],String(edges[5]*T));
  var good=0;
  for(var j=0;j<track.clips.numItems;j++){var c=track.clips[j];for(var i=0;i<6;i++)if(c.start.ticks/T===edges[i]&&c.end.ticks/T===edges[i+1]&&c.projectItem.getMediaPath()===fresh[i].fsName)good++;}
  if(good!==6)throw Error("回读结果 "+good);
  var st=p.save();if(st!==true&&st!==0)throw Error("保存失败");return "verified 6 clips; 17849..20009";
 }catch(e){
   for(var j=track.clips.numItems-1;j>=0;j--){var c=track.clips[j];if(c.start.ticks/T===edges[5]&&c.projectItem.getMediaPath()===last)c.remove(false,false);}
   for(var j=done.length-1;j>=0;j--){var i=done[j];items[i].changeMediaPath(File(base+old[i]+".mp4").fsName,true);}
   throw e;
 }
})();
