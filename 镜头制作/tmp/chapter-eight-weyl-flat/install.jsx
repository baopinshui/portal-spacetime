(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-weyl-flat/',folder='D:/传送门/剪辑/视频/';
 var start=133353,end=134317,duration=964;
 function pair(title){return [File(folder+'第八节_'+title+'.mp4'),File(folder+'逐帧无损/第八节_'+title+(title.indexOf('Weyl')>=0?'_曲率公式与场景参数.mov':'_场景参数.mov'))];}
 var prev=pair('桌前减速与随身钟归一_拉近逆时针_椅子渐隐连续环绕'),files=pair('不等大双门与Weyl联络平直');
 if(!s||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('工程或序列有变');
 if(s.end/T!==168503)throw Error('主序列总长已变');
 var tracks=[s.videoTracks[0],s.videoTracks[1]],total=s.end,ptr=s.getPlayerPosition().ticks,sel=s.getSelection(),markIn=s.getInPoint(),markOut=s.getOutPoint();
 function inside(track,a,b){
   var clips=track.clips,arr=[];
   for(var i=0;i<clips.numItems;i++)if(clips[i].start.ticks/T<b&&clips[i].end.ticks/T>a)arr.push(clips[i]);
   return arr;
 }
 function get(track,a,b,file){
    var x=inside(track,a,b),c=x[0];
    if(x.length!==1||!c||c.disabled||c.start.ticks/T!==a||c.end.ticks/T!==b||c.inPoint.ticks/T!==0||c.outPoint.ticks/T!==b-a||c.projectItem.getMediaPath()!==file.fsName||c.projectItem.isOffline())throw Error('轨道剪点不符 '+a+'..'+b+' actual '+(c?[c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T]:x.length));
    return c;
 }
 function save(){var t=p.save();if(t!==0&&t!==true)throw Error('保存失败');}
 function restore(){
    var old=s.getSelection(),i;
    for(i=0;i<old.length;i++)old[i].setSelected(0,0);
    for(i=0;i<sel.length;i++)sel[i].setSelected(1,1);
    s.setPlayerPosition(ptr);
 }
 function preflight(){
   for(var v=2;v<s.videoTracks.numTracks;v++){
     if(inside(s.videoTracks[v],start,end).length)throw Error('目标区间另有画面 '+v);
   }
   for(var j=0;j<2;j++){
     if(!files[j].exists||tracks[j].isLocked()||tracks[j].isMuted())throw Error('缺少素材或轨道不可用 '+j);
     get(tracks[j],133167,start,prev[j]);
   }
 }
 function empty(){for(var j=0;j<2;j++)if(inside(tracks[j],start,end).length)throw Error('目标区间已占用 '+j);}
 function done(){for(var j=0;j<2;j++)get(tracks[j],start,end,files[j]);}
 preflight();
 if(inside(tracks[0],start,end).length||inside(tracks[1],start,end).length){done();return 'already placed';}
 var disk=File(dir+'before-disk.prproj'),live=File(dir+'before-live.prproj');
 if(disk.exists||live.exists||!File(p.path).copy(disk.fsName))throw Error('磁盘备份失败');
 save();if(!File(p.path).copy(live.fsName))throw Error('实时备份失败');
 function add(path){
   var hits=p.rootItem.findItemsMatchingMediaPath(path.fsName,1);
   if(!hits.length){p.importFiles([path.fsName],true,p.rootItem,false);hits=p.rootItem.findItemsMatchingMediaPath(path.fsName,1);}
   if(hits.length!==1||hits[0].isOffline()||hits[0].getOutPoint(1).ticks/T!==duration||hits[0].getInPoint(1).ticks/T!==0)throw Error('素材时长或引用不符 '+path.fsName);
   return hits[0];
 }
 var items=[],j,i;
 for(j=0;j<2;j++)items.push(add(files[j]));
 preflight();empty();
 try{
   for(j=0;j<2;j++){
     tracks[j].overwriteClip(items[j],String(start*T));
     get(tracks[j],start,end,files[j]);
   }
   done();preflight();
   if(Number(s.end)!==Number(total)||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列总长或标记改变');
   restore();save();
 }catch(e){
   for(j=1;j>=0;j--){
     var z=inside(tracks[j],start,end);
     for(i=z.length-1;i>=0;i--)if(z[i].projectItem.nodeId===items[j].nodeId)z[i].remove(false,false);
   }
   preflight();restore();save();throw e;
 }
 return ['saved V1+V2',start,end,ptr/T,s.end/T].join(' ');
})()