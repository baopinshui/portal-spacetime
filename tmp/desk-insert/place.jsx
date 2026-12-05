(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),root=p.rootItem,lower=s.videoTracks[0],upper=s.videoTracks[1],files=[File("D:/传送门/剪辑/视频/第一节_形状无关性插片_取景加框.mp4"),File("D:/传送门/剪辑/视频/第一节_观察者与门面位置.mp4")];
 if(p.path!=File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!="传送门"||T!=4233600000)throw Error("活动序列有变");
 var exact=false;for(var i=0;i<lower.clips.numItems;i++){var c=lower.clips[i];
 if(c.start.ticks/T==11512 && c.end.ticks/T==11923 && c.projectItem.getMediaPath().indexOf("Desktop 2026.11.25 - 03.32.56.01.mp4")>=0 && Math.abs(c.getSpeed()-2.7)<.00001)exact=true;}
 if(!exact)throw Error("原录屏已被编辑");
 var tracks=[upper,lower],starts=[11512,11923],ends=[11923,12525],items=[],added=[];
 for(var i=0;i<2;i++){if(!files[i].exists)throw Error(files[i].fsName);for(var j=0;j<tracks[i].clips.numItems;j++){var c=tracks[i].clips[j];if(c.start.ticks/T<ends[i]&&c.end.ticks/T>starts[i])throw Error("轨道已被占用 "+c.name);}
 var matches=root.findItemsMatchingMediaPath(files[i].fsName,1);if(!matches||!matches.length){if(!p.importFiles([files[i].fsName],true,root,false))throw Error("导入失败");matches=root.findItemsMatchingMediaPath(files[i].fsName,1);}items.push(matches[0]);}
 try{
 for(var i=0;i<2;i++){var v=tracks[i];v.overwriteClip(items[i],String(starts[i]*T));var note=null;
 for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.start.ticks/T==starts[i]&&c.projectItem.nodeId==items[i].nodeId)note=c;}
 if(!note)throw Error("没有找到新片段");added.push(note);if(note.end.ticks/T!=ends[i])throw Error("出点变化");}
 var ok=p.save();if(ok!==true&&ok!==0)throw Error("保存失败");return [added[0].name,added[1].name,added[1].end.ticks/T].join("|");
 }catch(e){for(var j=added.length-1;j>=0;j--)added[j].remove(false,false);throw e;}
})();
