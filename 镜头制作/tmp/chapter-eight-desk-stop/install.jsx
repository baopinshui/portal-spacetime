(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-desk-stop/',folder='D:/传送门/剪辑/视频/';
 var start=133167,end=133353,duration=186;

 function pair(v,t){return [File(folder+v),File(folder+'逐帧无损/'+t)];}
 var prev=pair('第八节_自由释放与类时测地线_解析式.mp4','第八节_自由释放与类时测地线_解析式_双左三角_场景参数.mov'),replacement=pair('第八节_自由释放与类时测地线_缓行至桌前.mp4','第八节_自由释放与类时测地线_缓行至桌前_场景参数.mov'),files=pair('第八节_桌前减速与随身钟归一.mp4','第八节_桌前减速与随身钟归一_场景参数.mov');
 if(!s||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('工程或序列有变');
 if(s.end/T!==168438)throw Error('主序列总长已变');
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
     get(tracks[j],132494,start,prev[j]);if(!replacement[j].exists)throw Error("缺少新素材");
   }
 }
 function empty(){for(var j=0;j<2;j++)if(inside(tracks[j],start,end).length)throw Error('目标区间已占用 '+j);}
 function done(){for(var j=0;j<2;j++)get(tracks[j],start,end,files[j]);}
 preflight();
 empty();
 var work=[];
 for(var j=0;j<2;j++){
    var c=get(tracks[j],132494,start,prev[j]), it=c.projectItem, uses=0;
    if(!it.canChangeMediaPath())throw Error('不可重连');
    for(var q=0;q<p.sequences.numSequences;q++){var seq=p.sequences[q];
      for(var v=0;v<seq.videoTracks.numTracks;v++){var tr=seq.videoTracks[v];
        for(var n=0;n<tr.clips.numItems;n++){var t=tr.clips[n];
          if(t.projectItem&&t.projectItem.getMediaPath()===prev[j].fsName)uses++;
    }}}
    if(uses!==1)throw Error('使用次数变化');
    work.push({c:c,it:it,src:prev[j],dst:replacement[j],bin:it.name,title:c.name});
 }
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
 var changed=0;
 try{
   for(j=0;j<2;j++){
     var w=work[j];changed=j+1;
     w.it.changeMediaPath(w.dst.fsName,true);
     get(tracks[j],132494,start,w.dst);
     if(w.bin===File.decode(w.src.name))w.it.name=File.decode(w.dst.name);
     if(w.title===File.decode(w.src.name))w.c.name=File.decode(w.dst.name);
     prev[j]=w.dst;
   }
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
   for(j=changed-1;j>=0;j--){
     var w=work[j];w.it.changeMediaPath(w.src.fsName,true);w.it.name=w.bin;w.c.name=w.title;prev[j]=w.src;
   }
   preflight();restore();save();throw e;
 }
 return ['saved V1+V2',start,end,ptr/T,s.end/T].join(' ');
})()