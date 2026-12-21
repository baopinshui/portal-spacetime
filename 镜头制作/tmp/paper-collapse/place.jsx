(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0],root=p.rootItem;
 var a=15382,b=15660,e=16215,oldEnd=15990;
 function check(x,m){if(!x)throw Error(m);}
 function active(tr,lo,hi){var o=[];for(var i=0;i<tr.clips.numItems;i++){var c=tr.clips[i];if(c.start.ticks/T<hi && c.end.ticks/T>lo)o.push(c);}return o;}
 check(p.path===File("D:/传送门/剪辑/传送门.prproj").fsName && s.name==="传送门" && T===4233600000,"序列不符");
 var cur=active(v,a,e);check(cur.length===1,"区间有剪辑改动");
 var old=cur[0];check(old.start.ticks/T===14923 && old.end.ticks/T===oldEnd && old.inPoint.ticks/T===0 && old.getSpeed()===1 && old.projectItem.getMediaPath().indexOf("门面与门框能动张量_静能色标")>=0,"原镜头已变动");
 var oldID=old.projectItem.nodeId,names=["第一节_2+1d静能密度_色标居中","第一节_空间网格持续内流"],items=[];
 for(var j=0;j<2;j++){var f=File("D:/传送门/剪辑/视频/"+names[j]+".mp4");check(f.exists,"找不到素材 "+names[j]);var m=root.findItemsMatchingMediaPath(f.fsName,1);if(!m||!m.length){check(p.importFiles([f.fsName],true,root,false),"导入失败");m=root.findItemsMatchingMediaPath(f.fsName,1);}items.push(m[0]);}
 v.overwriteClip(items[0],String(T*a));v.overwriteClip(items[1],String(T*b));
 var shots=active(v,14923,e),x=[14923,a,b],y=[a,b,e],ids=[oldID,items[0].nodeId,items[1].nodeId];
 check(shots.length===3,"片段数量异常");
 for(var i=0;i<3;i++)check(shots[i].start.ticks/T===x[i] && shots[i].end.ticks/T===y[i] && shots[i].projectItem.nodeId===ids[i],"片段边界异常 "+i);
 var state=p.save();check(state===0||state===true,"保存失败");
 return x.join("|")+" -> "+e+" saved";
})()
