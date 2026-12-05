(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),a=27088,b=27578,track=s.videoTracks[0];
 var base="D:/传送门/剪辑/视频/";
 var src=File(base+"第二节_二维束缚测地线与门内临界像.mp4");
 var prev=File(base+"第二节_锥形奇点与局部展开.mp4");
 if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("工程或文件不符");
 var matched=false;
 for(var i=0;i<track.clips.numItems;i++){
   var c=track.clips[i],start=Number(c.start.ticks)/T,end=Number(c.end.ticks)/T;
   if(start<b && end>a)throw Error("插入区间已有画面");
   if(end===a && c.projectItem.getMediaPath()===prev.fsName)matched=true;
 }
 if(!matched)throw Error("前一镜头已移动");
 for(var k=1;k<s.videoTracks.numTracks;k++){var cc=s.videoTracks[k].clips;for(var x=0;x<cc.numItems;x++){if(cc[x].start.ticks/T<b && cc[x].end.ticks/T>a)throw Error("上层区间已有剪辑");}}
return "V1 27088-27578 clear";})();