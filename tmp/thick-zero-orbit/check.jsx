(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),lines=[],found=false;
 if(!s||s.name!="传送门"||p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||T!==4233600000)throw Error("wrong sequence");
 for(var k=0;k<s.videoTracks.numTracks;k++){var cs=s.videoTracks[k].clips;for(var i=0;i<cs.numItems;i++){
 var c=cs[i],a=c.start.ticks/T,b=c.end.ticks/T;
 if(a<26300&&b>24962)lines.push([k,a,b,c.name].join("|"));
 if(k===0&&b===25535&&c.projectItem.getMediaPath()===File("D:/传送门/剪辑/视频/第二节_从外缘穿过门框_B到A.mp4").fsName)found=true;
 if(a<26294&&b>25535)throw Error("已有画面："+c.name);
 }}
 if(!found)throw Error("前镜不匹配");
 return lines.join("\n");
})();
