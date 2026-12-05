(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0];
 if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门")throw Error("工程已变更");
 var sections=[[16215,16512,"第二节_从二维到三维_章节标题"],[16512,16901,"第二节_回到桌面曲面"]];
 for(var j=0;j<2;j++){
 var row=sections[j],c=null;for(var i=0;i<v.clips.numItems;i++){var t=v.clips[i];if(Number(t.start.ticks)/T===row[0]){c=t;break;}}
 var old=File("D:/传送门/剪辑/视频/"+row[2]+".mp4"),f=File("D:/传送门/剪辑/视频/"+row[2]+"_60p.mp4");
 if(!c||!f.exists||(c.projectItem.getMediaPath()!==old.fsName && c.projectItem.getMediaPath()!==f.fsName))throw Error("素材已变化");
 var item=c.projectItem;if(item.getMediaPath()!==f.fsName)item.changeMediaPath(f.fsName,true);if(item.getMediaPath()!==f.fsName)throw Error("回链失败");
 var outp=new Time();outp.ticks=String(T*(row[1]-row[0]));c.outPoint=outp; if(Number(c.end.ticks)/T!==row[1]){
 var end=new Time();end.ticks=String(T*row[1]);c.end=end;
 }
 if(Number(c.end.ticks)/T!==row[1]||Number(c.outPoint.ticks)/T!==row[1]-row[0])throw Error("仍有边界异常 "+c.end.ticks/T+" / "+c.outPoint.ticks/T);
 }
 var status=p.save();if(status!==0&&status!==true)throw Error("保存失败");return "saved 343 + 297 + 389";
})()

