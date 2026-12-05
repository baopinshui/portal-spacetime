(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0],root=p.rootItem;
 function check(x,why){if(!x)throw Error(why);}
 function overlap(track,a,b){var r=[];for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];if(c.start.ticks/T<b&&c.end.ticks/T>a)r.push(c);}return r;}
 var edges=[15872,16215,16512,16901];
 check(p.path===File("D:/传送门/剪辑/传送门.prproj").fsName && s.name==="传送门" && T===4233600000,"序列不符");
 var old=overlap(v,edges[0],edges[3]);
 check(old.length===1 && old[0].start.ticks/T===15660 && old[0].end.ticks/T===16215 && old[0].projectItem.getMediaPath().indexOf("网格持续内流_红叉左移")>=0 && old[0].getSpeed()===1 && old[0].inPoint.ticks/T===0,"区间剪辑已变化");
 var original=old[0].projectItem.nodeId;
 var names=["第一节_网格退场与绕向桌前","第二节_从二维到三维_章节标题","第二节_回到桌面曲面"],items=[];
 for(var j=0;j<3;j++){var f=File("D:/传送门/剪辑/视频/"+names[j]+".mp4");check(f.exists,"缺少素材");var m=root.findItemsMatchingMediaPath(f.fsName,1);if(!m||!m.length){check(p.importFiles([f.fsName],true,root,false),"导入失败");m=root.findItemsMatchingMediaPath(f.fsName,1);}items.push(m[0]);}
 for(var j=0;j<3;j++){v.overwriteClip(items[j],String(T*edges[j]));}
 var q=overlap(v,15660,16901);
 check(q.length===4 && q[0].start.ticks/T===15660 && q[0].end.ticks/T===edges[0] && q[0].projectItem.nodeId===original,"前片段边界异常");
 for(var j=0;j<3;j++)check(q[j+1].start.ticks/T===edges[j]&&q[j+1].end.ticks/T===edges[j+1]&&q[j+1].projectItem.nodeId===items[j].nodeId,"新镜头边界异常 "+j);
 var ok=p.save();check(ok===0||ok===true,"保存失败");return edges.join("|")+" saved";
})()
