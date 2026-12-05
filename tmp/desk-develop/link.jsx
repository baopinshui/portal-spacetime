(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0],root=p.rootItem,d="D:/传送门/剪辑/视频/";
 var old=File(d+"第一节_半尺寸折纸与俯拍展开.mp4"),first=File(d+"第一节_折纸构造与孔内跟拍_舒缓版.mp4"),second=File(d+"第一节_半柱面展平与红线.mp4");
 if(p.path!=File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!="传送门"||T!=4233600000||!first.exists||!second.exists)throw Error("素材或序列变化");
 var existing=null,newclip=null,r,items;
 for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.end.ticks/T>9198&&c.start.ticks/T<10019)throw Error("新镜头范围已被占用");
 if(c.start.ticks/T==8074&&c.end.ticks/T==9198&&c.projectItem.getMediaPath()==old.fsName)existing=c.projectItem;}
 if(!existing||!existing.canChangeMediaPath())throw Error("原片段不匹配");
 items=root.findItemsMatchingMediaPath(second.fsName,1);
 if(!items||!items.length){if(!p.importFiles([second.fsName],true,root,false))throw Error("导入失败");items=root.findItemsMatchingMediaPath(second.fsName,1);}
 var item=items[0];
 try{
 existing.changeMediaPath(first.fsName,true);
 if(existing.getMediaPath()!=first.fsName)throw Error("媒体重连失败");
 v.overwriteClip(item,String(9198*T));
 for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.start.ticks/T==9198&&c.projectItem.nodeId==item.nodeId)newclip=c;}
 if(!newclip||newclip.end.ticks/T!=10019)throw Error("片尾与配音范围不一致");
 var status=p.save();if(status!==0&&status!==true)throw Error("保存状态 "+status);
 return [existing.getMediaPath(),newclip.projectItem.getMediaPath(),newclip.start.ticks/T,newclip.end.ticks/T].join("|");
 }catch(e){if(newclip)newclip.remove(false,false);if(existing.getMediaPath()==first.fsName)existing.changeMediaPath(old.fsName,true);throw e;}
})();
