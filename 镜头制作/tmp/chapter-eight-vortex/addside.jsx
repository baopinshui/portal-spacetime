(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-vortex/',folder='D:/传送门/剪辑/视频/';
 var prev=File(folder+'第八节_Weyl场与矢量模长.mp4');
 var files=[File(folder+'第八节_回望中心柱与柱坐标度规.mp4'),File(folder+'第八节_环形房间自由涡场.mp4'),File(folder+'第八节_零测地线的重参数化.mp4')];
 var before=129179,cut=129515,oldEnd=129548,end=130640,keys=[cut,129865,130202,end];
 if(!s||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('工程或序列有变');
 var v1=s.videoTracks[0],duration=s.end,ptr=s.getPlayerPosition().ticks,sel=s.getSelection(),markIn=s.getInPoint(),markOut=s.getOutPoint();
 function time(k){var u=new Time();u.ticks=String(k*T);return u;}
 function inside(track,a,b){
   var clips=track.clips,arr=[];
   for(var i=0;i<clips.numItems;i++)if(clips[i].start.ticks/T<b&&clips[i].end.ticks/T>a)arr.push(clips[i]);
   return arr;
 }
 function get(track,a,b,file){
    var x=inside(track,a,b),c=x[0];
    if(x.length!==1||!c||c.disabled||c.start.ticks/T!==a||c.end.ticks/T!==b||c.inPoint.ticks/T!==0||c.outPoint.ticks/T!==b-a||c.projectItem.getMediaPath()!==file.fsName)throw Error('轨道剪点不符 '+a+'..'+b+' actual '+(c?[c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T]:x.length));
    return c;
 }
 function save(){var t=p.save();if(t!==0&&t!==true)throw Error('保存失败');}
 function restore(){
    var old=s.getSelection(),i;
    for(i=0;i<old.length;i++)old[i].setSelected(0,0);
    for(i=0;i<sel.length;i++)sel[i].setSelected(1,1);
    s.setPlayerPosition(ptr);
 }
 var v2=s.videoTracks[1],art=[],i,j;
 if(!v2||v2.isLocked()||v2.isMuted())throw Error('V2 不可用');
 function original(){
   for(var i=0;i<files.length;i++)get(v1,keys[i],keys[i+1],files[i]);
 }
 function match(){
   original();
   for(var i=0;i<3;i++)get(v2,keys[i],keys[i+1],art[i]);
 }
 original();
 for(j=0;j<3;j++){
   art[j]=File(files[j].fsName.replace(/.mp4$/,'_场景参数.mov'));
   if(!art[j].exists)throw Error('素材缺失 '+art[j].fsName);
 }
 if(inside(v2,cut,end).length){match();return 'already placed';}
 var disk=File(dir+'before-side-disk.prproj'),live=File(dir+'before-side-live.prproj');
 if(disk.exists||live.exists||!File(p.path).copy(disk.fsName))throw Error('磁盘备份');
 save();if(!File(p.path).copy(live.fsName))throw Error('实时备份');
 function add(path,length){
   var hits=p.rootItem.findItemsMatchingMediaPath(path.fsName,1);
   if(!hits.length){p.importFiles([path.fsName],true,p.rootItem,false);hits=p.rootItem.findItemsMatchingMediaPath(path.fsName,1);}
   if(hits.length!==1||hits[0].isOffline()||hits[0].getOutPoint(1).ticks/T!==length||hits[0].getInPoint(1).ticks/T!==0)throw Error('素材时长或引用不符 '+path.fsName);
   return hits[0];
 }
 var items=[];
 for(j=0;j<3;j++)items.push(add(art[j],keys[j+1]-keys[j]));
 original();
 try{
   for(j=0;j<3;j++){
     v2.overwriteClip(items[j],String(keys[j]*T));
     get(v2,keys[j],keys[j+1],art[j]);
   }
   match();
   if(Number(s.end)!==Number(duration)||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列总长或标记改变');
   restore();save();
 }catch(e){
   var z=inside(v2,cut,end);
   for(i=z.length-1;i>=0;i--){
     var id=z[i].projectItem.nodeId;
     for(j=0;j<3;j++)if(id===items[j].nodeId){z[i].remove(false,false);break;}
   }
   original();restore();save();throw e;
 }
 return ['saved V2',keys.join(','),ptr/T,s.end/T].join(' ');
})()