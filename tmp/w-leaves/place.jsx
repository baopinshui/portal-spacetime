(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0],base="D:/传送门/剪辑/视频/";
 var old=File(base+"第二节_第四方向截面旋转与立体门剖切.mp4"),f=File(base+"第二节_单层薄片错开与立体门剖切.mp4");
 if(!f.exists||p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("工程或文件不符");
 var clip=null;
 for(var i=0;i<v.clips.numItems;i++){var c=v.clips[i];if(Number(c.start.ticks)/T===17411)clip=c;}
 if(!clip||clip.projectItem.getMediaPath()!==old.fsName||clip.end.ticks/T!==17849||clip.inPoint.ticks/T!==0||clip.outPoint.ticks/T!==438)throw Error("当前剪点或源素材已改变");
 var found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
 if(!found||!found.length){if(!p.importFiles([f.fsName],true,p.rootItem,false))throw Error("导入失败");found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
 v.overwriteClip(found[0],String(17411*T));
 for(var i=0;i<v.clips.numItems;i++){var c=v.clips[i];if(c.start.ticks/T===17411&&c.end.ticks/T===17849&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===438&&c.projectItem.getMediaPath()===f.fsName){var saved=p.save();if(saved===0||saved===true)return c.name+" verified";}}
 throw Error("替换验证失败");
})();
