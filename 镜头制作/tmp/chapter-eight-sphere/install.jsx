(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-sphere/',folder='D:/传送门/剪辑/视频/';
 var prev=File(folder+'第八节_回到书桌与度规相容性.mp4'),gr=File(folder+'第八节_球面切空间与平行输运.mp4'),weyl=File(folder+'第八节_Weyl场与矢量模长.mp4');
 var before=128597,cut=128890,oldEnd=128954,split=129179,end=129548;
 if(!s||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('工程或序列有变');
 var v1=s.videoTracks[0],duration=s.end,ptr=s.getPlayerPosition().ticks,sel=s.getSelection(),markIn=s.getInPoint(),markOut=s.getOutPoint();
 function time(k){var u=new Time();u.ticks=String(k*T);return u;}
 function inside(track,a,b){
   var clips=track.clips,arr=[];
   for(var i=0;i<clips.numItems;i++)if(clips[i].start.ticks/T<b&&clips[i].end.ticks/T>a)arr.push(clips[i]);
   return arr;
 }
 function get(a,b,file){
    var x=inside(v1,a,b),c=x[0];
    if(x.length!==1||!c||c.disabled||c.start.ticks/T!==a||c.end.ticks/T!==b||c.inPoint.ticks/T!==0||c.outPoint.ticks/T!==b-a||c.projectItem.getMediaPath()!==file.fsName)throw Error('V1 原剪点不符 '+a+'..'+b+' actual '+(c?[c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T]:x.length));
    return c;
 }
 function save(){var t=p.save();if(t!==0&&t!==true)throw Error('保存失败');}
 function restore(){
    var old=s.getSelection(),i;
    for(i=0;i<old.length;i++)old[i].setSelected(0,0);
    for(i=0;i<sel.length;i++)sel[i].setSelected(1,1);
    s.setPlayerPosition(ptr);
 }
 if(!gr.exists||!weyl.exists)throw Error('影片缺失');
 if(inside(v1,oldEnd,end).length){get(before,cut,prev);get(cut,split,gr);get(split,end,weyl);return 'already placed';}
 var old=get(before,oldEnd,prev),v,i;
 for(v=1;v<s.videoTracks.numTracks;v++)if(inside(s.videoTracks[v],cut,end).length)throw Error('目标有其他视频 '+v);
 var disk=File(dir+'before-disk.prproj'),live=File(dir+'before-live.prproj');
 if(disk.exists||live.exists||!File(p.path).copy(disk.fsName))throw Error('磁盘备份');
 save();if(!File(p.path).copy(live.fsName))throw Error('实时备份');
 function add(path,length){
   var hits=p.rootItem.findItemsMatchingMediaPath(path.fsName,1);
   if(!hits.length){p.importFiles([path.fsName],true,p.rootItem,false);hits=p.rootItem.findItemsMatchingMediaPath(path.fsName,1);}
   if(hits.length!==1||hits[0].isOffline()||hits[0].getOutPoint(1).ticks/T!==length||hits[0].getInPoint(1).ticks/T!==0)throw Error('素材时长或引用不符 '+path.fsName);
   return hits[0];
 }
 var left=add(gr,split-cut),right=add(weyl,end-split);
 old=get(before,oldEnd,prev);
 try{
   old.outPoint=time(cut-before);old.end=time(cut);
   get(before,cut,prev);
   v1.overwriteClip(left,String(cut*T));
   get(cut,split,gr);
   v1.overwriteClip(right,String(split*T));
   get(before,cut,prev);get(cut,split,gr);get(split,end,weyl);
   if(Number(s.end)!==Number(duration)||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列总长或标记改变');
   restore();save();
 }catch(e){
   var z=inside(v1,cut,end);
   for(i=z.length-1;i>=0;i--){
     var id=z[i].projectItem.nodeId;
     if(id===left.nodeId||id===right.nodeId)z[i].remove(false,false);
   }
   old.outPoint=time(oldEnd-before);old.end=time(oldEnd);get(before,oldEnd,prev);restore();save();throw e;
 }
 return ['saved',before,cut,split,end,ptr/T,s.end/T,old.projectItem.getOutPoint(1).ticks/T,gr.fsName,weyl.fsName].join(' ');
})()