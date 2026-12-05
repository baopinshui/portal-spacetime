(function(){
var project=app.project,seq=project.activeSequence,T=Number(seq.timebase),base="D:/传送门/剪辑/视频/",old=File(base+"第二节_薄门面与固有长度_翻纸环绕.mp4").fsName,replacement=File(base+"第二节_薄门面与固有长度_翻纸环绕_32768步.mp4"),label=File(base+"注释_紫黑斜线与束缚测地线.png").fsName;
if(project.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||seq.name!=="传送门"||T!==4233600000||!replacement.exists)throw Error("工程或新素材不匹配");
var shot=null,note=null,count=0;
for(var i=0;i<seq.videoTracks.numTracks;i++){var clips=seq.videoTracks[i].clips;for(var j=0;j<clips.numItems;j++){var c=clips[j],path=c.projectItem.getMediaPath();
if(path===old){count++;if(i===0&&c.start.ticks/T===26294&&c.end.ticks/T===26836)shot=c;}
if(path===label&&i===1&&c.start.ticks/T===26558&&c.end.ticks/T===26781)note=c;
}}
if(!shot||!note||count!==1||!shot.projectItem.canChangeMediaPath())throw Error("需复查片段或注释");
shot.projectItem.changeMediaPath(replacement.fsName,true);
if(shot.projectItem.getMediaPath()!==replacement.fsName||shot.inPoint.ticks/T!==0||shot.outPoint.ticks/T!==542)throw Error("重新链接失败");
note.remove(false,false);
var v=seq.videoTracks[1].clips;for(var j=0;j<v.numItems;j++)if(v[j].start.ticks/T===26558&&v[j].projectItem.getMediaPath()===label)throw Error("注释仍在序列");
if(shot.start.ticks/T!==26294||shot.end.ticks/T!==26836)throw Error("边界变化");
var result=project.save();if(result!==true&&result!==0)throw Error("保存失败");return "saved shot and removed V2 annotation";
})();
