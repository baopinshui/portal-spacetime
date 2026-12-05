(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0],start=17411,end=17849,root=p.rootItem;
 var file=File("D:/传送门/剪辑/视频/第二节_第四方向截面旋转与立体门剖切.mp4");
 if(p.path!=File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!="传送门"||T!=4233600000||!file.exists)throw Error("素材或序列不符");
 var join=false;
 for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.end.ticks/T==start && c.projectItem.getMediaPath().indexOf("传送门渐隐与嵌入曲面渐显")>=0)join=true;
 if(c.start.ticks/T<end && c.end.ticks/T>start)throw Error("V1 范围已占用 "+c.name);}
 if(!join)throw Error("前一镜头的出点发生变化");
 var items=root.findItemsMatchingMediaPath(file.fsName,1);
 if(!items||!items.length){if(!p.importFiles([file.fsName],true,root,false))throw Error("导入失败");items=root.findItemsMatchingMediaPath(file.fsName,1);}
 var item=items[0];v.overwriteClip(item,String(T*start));
 for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.projectItem.nodeId==item.nodeId && c.start.ticks/T==start){
    if(c.end.ticks/T!=end){c.remove(false,false);throw Error("素材时长不符");}
    var status=p.save();if(status!==0 && status!==true)throw Error("保存结果 "+status);
    return [c.name,c.start.ticks/T,c.end.ticks/T].join("|");}}
 throw Error("找不到新增片段");
})();




