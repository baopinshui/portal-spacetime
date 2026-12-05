(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,a=52696,b=53452;
 var path=File('D:/传送门/剪辑/传送门.prproj');
 if(!p||p.path!==path.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('序列不符');
 var tr=s.videoTracks[0],prev=null;
 for(var j=0;j<s.videoTracks.numTracks;j++)for(var i=0;i<s.videoTracks[j].clips.numItems;i++){
   var c=s.videoTracks[j].clips[i],x=Number(c.start.ticks)/T,y=Number(c.end.ticks)/T;
   if(x<b&&y>a)throw Error('目标时段已有画面 '+c.name);
   if(j===0&&y===a)prev=c;
 }
 if(!prev||prev.projectItem.getMediaPath()!==File('D:/传送门/剪辑/视频/第四节_A门双钟_持续环绕.mp4').fsName)throw Error('上镜已变化');
 if(!p.save())throw Error('保存失败');
 return a+' '+b+' '+s.getPlayerPosition().ticks;
})()
