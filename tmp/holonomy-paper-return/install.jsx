(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),start=48683,end=49654;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||T!==4233600000)throw Error('工程或序列不符');
 var file=File('D:/传送门/剪辑/视频/第四节_时间和乐与纸面滑孔_左右分屏.mp4'),tr=s.videoTracks[0],previous=false;
 if(!file.exists)throw Error('素材缺失');
 for(var j=0;j<tr.clips.numItems;j++){
   var clip=tr.clips[j],a=clip.start.ticks/T,b=clip.end.ticks/T;
   if(b===start&&a===48153)previous=true;
   if(a<end&&b>start)throw Error('目标区间已占用');
 }
 if(!previous)throw Error('前一镜剪辑点有变化');
 var items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
 if(!items.length){p.importFiles([file.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
 if(!items.length)throw Error('导入失败');
 tr.overwriteClip(items[0],String(start*T));
 for(var j=0;j<tr.clips.numItems;j++){
   var c=tr.clips[j];
   if(c.start.ticks/T===start&&c.projectItem.nodeId===items[0].nodeId){
     if(c.end.ticks/T!==end){c.remove(false,false);throw Error('时长错误');}
     if(!p.save())throw Error('未保存');return [c.start.ticks/T,c.end.ticks/T,s.getPlayerPosition().ticks].join('|');
   }
 }
 throw Error('无法核对片段');
})()
