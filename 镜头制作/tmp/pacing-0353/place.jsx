(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),root=p.rootItem,v=s.videoTracks[0],from=13986,mid=14382,end=14923;
 function check(ok,why){if(!ok)throw Error(why);}
 function start(c){return Number(c.start.ticks)/T;}
 function stop(c){return Number(c.end.ticks)/T;}
 function covering(track,a,b){var out=[];for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];if(start(c)<b && stop(c)>a)out.push(c);}return out;}
 check(p.path===File("D:/传送门/剪辑/传送门.prproj").fsName&&s.name==="传送门"&&T===4233600000,"序列不符");
 var current=covering(v,from,end);
 check(current.length===2 && start(current[0])===13715 && stop(current[0])===mid && current[0].projectItem.getMediaPath().indexOf("句末渐隐")>=0 && start(current[1])===mid && stop(current[1])===14846 && current[1].projectItem.getMediaPath().indexOf("经纬网格")>=0,"区间素材已变化");
 var original=current[0].projectItem.nodeId,originalIn=String(current[0].inPoint.ticks),files=[],names=["第一节_超静态度规_缓推孔口.mp4","第一节_静态观者与三速测地线_放缓.mp4"];
 for(var j=0;j<2;j++){var f=File("D:/传送门/剪辑/视频/"+names[j]);check(f.exists,"缺少素材");var matches=root.findItemsMatchingMediaPath(f.fsName,1);if(!matches||!matches.length){check(p.importFiles([f.fsName],true,root,false),"导入失败");matches=root.findItemsMatchingMediaPath(f.fsName,1);}check(matches&&matches.length,"找不到导入素材");files.push(matches[0]);}
 v.overwriteClip(files[0],String(T*from));
 v.overwriteClip(files[1],String(T*mid));
 var clips=covering(v,13715,end);
 check(clips.length===3 && start(clips[0])===13715 && stop(clips[0])===from && clips[0].projectItem.nodeId===original && String(clips[0].inPoint.ticks)===originalIn,"切点之前的镜头检查失败");
 check(start(clips[1])===from && stop(clips[1])===mid && clips[1].projectItem.nodeId===files[0].nodeId && start(clips[2])===mid && stop(clips[2])===end && clips[2].projectItem.nodeId===files[1].nodeId,"区间出入点异常");
 var result=p.save();check(result===0||result===true,"项目保存失败 "+result);
 return [from,mid,end,"saved"].join("|");
})()
