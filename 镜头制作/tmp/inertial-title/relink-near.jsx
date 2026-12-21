(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),old=File("D:/传送门/剪辑/视频/第三节_门的惯性运动_定焦穿门.mp4"),next=File("D:/传送门/剪辑/视频/第三节_门的惯性运动_近场升格.mp4");
 if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000||!next.exists)throw Error("未找到对应序列或成片");
 var clips=s.videoTracks[0].clips,c=null;
 for(var i=0;i<clips.numItems;i++)if(clips[i].start.ticks/T===27948)c=clips[i];
 if(!c||c.end.ticks/T!==28259||c.projectItem.getMediaPath()!==old.fsName)throw Error("当前素材已变化");
 var id=c.nodeId;c.projectItem.changeMediaPath(next.fsName,true);
 if(c.nodeId!==id||c.projectItem.getMediaPath()!==next.fsName||c.start.ticks/T!==27948||c.end.ticks/T!==28259||c.outPoint.ticks/T!==311)throw Error("片段核对失败");
 var saved=p.save();if(saved!==true&&saved!==0)throw Error("保存失败");
 return c.projectItem.getMediaPath();
})();
