(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0],a=27948;
 var folder="D:/传送门/剪辑/视频/",old=File(folder+"第三节_惯性门迎面驶近.mp4"),next=File(folder+"第三节_惯性门匀速升格.mp4"),source=File(folder+"第三节_门的惯性运动_标题慢读.mp4");
 if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000||!next.exists)throw Error("工程或素材异常");
 function at(n){for(var j=0;j<v.clips.numItems;j++)if(v.clips[j].start.ticks/T===n)return v.clips[j];}
 function expect(n,path,duration,head){var c=at(n);if(!c||c.projectItem.getMediaPath()!==path.fsName||c.end.ticks/T!==n+duration||c.inPoint.ticks/T!==head||c.outPoint.ticks/T!==head+duration)throw Error("剪点不符 "+n);return c;}
 var first=expect(a,old,122,0),tail=expect(a+122,source,261,50);
 var hits=p.rootItem.findItemsMatchingMediaPath(next.fsName,1);
 if(!hits||!hits.length){p.importFiles([next.fsName],true,p.rootItem,false);hits=p.rootItem.findItemsMatchingMediaPath(next.fsName,1);}
 if(!hits||!hits.length)throw Error("未能导入");
 first.remove(false,false);
 var dt=new Time();dt.ticks=String(-12*T);tail.move(dt);
 expect(a+110,source,261,50);
 v.overwriteClip(hits[0],String(a*T));
 expect(a,next,121,0);expect(a+121,source,250,61);
 var saved=p.save();if(saved!==true&&saved!==0)throw Error("保存失败");return "Verified 121 + 250 = 371 frames";
})();
