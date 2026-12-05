(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),base="D:/传送门/剪辑/视频/绿板署名/",track=s.videoTracks[0];
 var edges=[17849,18225,18614,18898,19215,19506],names=["第二节_对照入口半径R","第二节_门缘半厚度a_近景","第二节_两层间隔的一半h","第二节_纸面连接圆半径h","第二节_穿门固有长度πh"];
 var original=File(base+"第二节_立体门与跑道靠拢_推近.mp4"),item=null;
 if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("工程或序列切换");
 for(var j=0;j<track.clips.numItems;j++){
  var c=track.clips[j],a=c.start.ticks/T,b=c.end.ticks/T;
  if(a>=edges[5]||b<=edges[0])continue;
  if(a===edges[0]&&b===edges[1]&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===376&&c.getSpeed()===1&&c.projectItem.getMediaPath()===original.fsName)item=c.projectItem;
  else throw Error("目标区间已有改动");
 }
 if(!item||!item.canChangeMediaPath())throw Error("首段不符");
 var files=[],items=[];
 for(var j=0;j<5;j++){files[j]=File(base+names[j]+".mp4");if(!files[j].exists)throw Error(files[j].fsName);}
 for(var j=1;j<5;j++){var f=files[j],found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
  if(!found||!found.length){if(!p.importFiles([f.fsName],true,p.rootItem,false))throw Error("导入失败");found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}items[j]=found[0];}
 item.changeMediaPath(files[0].fsName,true);
 if(item.getMediaPath()!==files[0].fsName)throw Error("首段重连失败");
 for(var j=1;j<5;j++)track.overwriteClip(items[j],String(edges[j]*T));
 var good=0;
 for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];for(var j=0;j<5;j++)if(c.start.ticks/T===edges[j]&&c.end.ticks/T===edges[j+1]&&c.inPoint.ticks/T===0&&c.projectItem.getMediaPath()===files[j].fsName)good++;}
 if(good!==5)throw Error("未通过回读 "+good);
 var saved=p.save();if(saved!==true&&saved!==0)throw Error("保存返回 "+saved);
 return "verified 5 clips 17849..19506";
})();
