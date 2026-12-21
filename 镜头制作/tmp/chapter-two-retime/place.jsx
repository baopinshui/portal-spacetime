(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0],root=p.rootItem;
 if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("序列不符");
 var dir="D:/传送门/剪辑/视频/",prev="第二节_回到桌面曲面_60p.mp4",hyper="第二节_四维嵌入与传送门连续变形.mp4";
 var rows=[[16512,16781,"第二节_章节收尾_紧凑.mp4"],[16781,17291,hyper],[17291,17411,"第二节_从传送门回到嵌入曲面.mp4"]];
 function within(){var a=[];for(var i=0;i<v.clips.numItems;i++){var c=v.clips[i];if(c.start.ticks/T<17411 && c.end.ticks/T>16512)a.push(c);}return a;}
 function matches(c,a,b,n){return c && c.start.ticks/T===a && c.end.ticks/T===b && c.inPoint.ticks/T===0 && c.outPoint.ticks/T===b-a && c.projectItem.getMediaPath()===File(dir+n).fsName;}
 var old=within();
 if(old.length!==2||!matches(old[0],16512,16901,prev)||!matches(old[1],16901,17411,hyper))throw Error("现有剪点已变");
 var items=[];for(var j=0;j<3;j++){var f=File(dir+rows[j][2]);if(!f.exists)throw Error("找不到素材");
 var found=root.findItemsMatchingMediaPath(f.fsName,1);
 if(!found||!found.length){if(!p.importFiles([f.fsName],true,root,false))throw Error("导入失败"); found=root.findItemsMatchingMediaPath(f.fsName,1);}
 items.push(found[0]);}
 for(var j=0;j<3;j++){v.overwriteClip(items[j],String(T*rows[j][0]));}
 var result=within();if(result.length!==3)throw Error("镜头数量不符");
 for(var j=0;j<3;j++){var r=rows[j];if(!matches(result[j],r[0],r[1],r[2]))throw Error("镜头出入点不符 "+j);}
 var status=p.save();if(status!==0 && status!==true)throw Error("保存失败");return "16512-16781-17291-17411 saved";
})();
