(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-metric/',folder='D:/传送门/剪辑/视频/';
 var prev=File(folder+'第八节_大小的和乐_Weyl几何_定轨绕柱升格.mp4'),next=File(folder+'第八节_回到书桌与度规相容性.mp4');
 var before=128332,cut=128597,oldEnd=128637,end=128954;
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
 if(!next.exists)throw Error('素材缺失');
 if(inside(v1,oldEnd,end).length){get(before,cut,prev);get(cut,end,next);return 'already placed';}
 var old=get(before,oldEnd,prev),v,i;
 for(v=1;v<s.videoTracks.numTracks;v++)if(inside(s.videoTracks[v],cut,end).length)throw Error('目标有其他视频 '+v);
 var disk=File(dir+'cut-disk.prproj'),live=File(dir+'cut-live.prproj');
 if(disk.exists||live.exists||!File(p.path).copy(disk.fsName))throw Error('磁盘备份');
 save();if(!File(p.path).copy(live.fsName))throw Error('实时备份');
 var hits=p.rootItem.findItemsMatchingMediaPath(next.fsName,1);
 if(!hits.length){p.importFiles([next.fsName],true,p.rootItem,false);hits=p.rootItem.findItemsMatchingMediaPath(next.fsName,1);}
 if(hits.length!==1||hits[0].isOffline()||hits[0].getOutPoint(1).ticks/T!==end-cut||hits[0].getInPoint(1).ticks/T!==0)throw Error('素材时长或引用不符');
 var fresh=hits[0];get(before,oldEnd,prev);
 try{
   old.outPoint=time(cut-before);old.end=time(cut);
   get(before,cut,prev);
   v1.overwriteClip(fresh,String(cut*T));
   get(before,cut,prev);get(cut,end,next);
   if(Number(s.end)!==Number(duration)||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列总长或标记改变');
   restore();save();
 }catch(e){
   var z=inside(v1,cut,end);
   for(i=z.length-1;i>=0;i--)if(z[i].projectItem.nodeId===fresh.nodeId)z[i].remove(false,false);
   old.outPoint=time(oldEnd-before);old.end=time(oldEnd);get(before,oldEnd,prev);restore();save();throw e;
 }
 return ['saved',before,cut,end,ptr/T,s.end/T,old.projectItem.getOutPoint(1).ticks/T,next.fsName].join(' ');
})()