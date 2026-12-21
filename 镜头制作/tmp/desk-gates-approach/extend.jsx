(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),dir='D:/传送门/剪辑/视频/';
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||T!==4233600000)throw Error('序列不符');
 var start=47094,join=48357,end=49416,tr=s.videoTracks[0];
 var approach=File(dir+'第四节_双门前运镜与持续升格.mp4'),old=File(dir+'第四节_重提原题_固定镜头快退.mp4'),bg=File(dir+'第四节_重提原题_双门慢镜背景与快退.mp4');
 if(!approach.exists||!bg.exists)throw Error('新素材未齐');
 var prev=false,next=null;
 for(var j=0;j<tr.clips.numItems;j++){
   var c=tr.clips[j],a=c.start.ticks/T,b=c.end.ticks/T;
   if(b===start&&a===46712)prev=true;
   if(a<join&&b>start)throw Error('目标空隙已变化');
   if(a===join&&b===end&&c.projectItem.getMediaPath()===old.fsName&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===1059)next=c;
 }
 if(!prev||!next||!next.projectItem.canChangeMediaPath())throw Error('前后片段已变更');
 var list=p.rootItem.findItemsMatchingMediaPath(approach.fsName,1);
 if(!list.length){p.importFiles([approach.fsName],true,p.rootItem,false);list=p.rootItem.findItemsMatchingMediaPath(approach.fsName,1);}
 if(!list.length)throw Error('新素材导入失败');
 var item=list[0],placed=null,n=next.projectItem,name=n.name;
 try{
   if(Math.round(Number(item.getOutPoint(1).ticks)/T)-Math.round(Number(item.getInPoint(1).ticks)/T)!==join-start)throw Error('源素材长度不符');
   tr.overwriteClip(item,String(start*T));
   for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];if(c.start.ticks/T===start&&c.projectItem.nodeId===item.nodeId)placed=c;}
   if(!placed||placed.end.ticks/T!==join)throw Error('入点或出点错误');
   n.changeMediaPath(bg.fsName,true);
   if(n.getMediaPath()!==bg.fsName||next.start.ticks/T!==join||next.end.ticks/T!==end)throw Error('原题底图时间有变化');
   n.name='第四节_重提原题_双门慢镜背景与快退';
   if(!p.save())throw Error('保存失败');
   return [placed.start.ticks/T,placed.end.ticks/T,next.end.ticks/T,n.getMediaPath(),s.getPlayerPosition().ticks].join('|');
 } catch(err){
   if(n.getMediaPath()===bg.fsName){n.changeMediaPath(old.fsName,true);n.name=name;}
   if(placed)placed.remove(false,false);throw err;
 }
})()
