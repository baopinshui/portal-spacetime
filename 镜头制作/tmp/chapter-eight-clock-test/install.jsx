(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-clock-test/',media='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj');
 if(!s||p.path!==project.fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('请确认主序列');
 var jobs=[[135268, 135637, "D:/传送门/剪辑/视频/第八节_时钟方块与不等大双门.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_时钟方块与不等大双门_场景参数.mov"], [135637, 135824, "D:/传送门/剪辑/视频/第八节_时钟方块从A门穿至B门.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_时钟方块从A门穿至B门_场景参数.mov"], [135824, 136167, "D:/传送门/剪辑/视频/第八节_小方块变焦与双倍钟速.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_小方块变焦与双倍钟速_场景参数.mov"], [136167, 136523, "D:/传送门/剪辑/视频/第八节_相机弧线穿门与外界线度.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_相机弧线穿门与外界线度_场景参数.mov"], [136523, 136762, "D:/传送门/剪辑/视频/第八节_外界大时钟变焦与半速走时.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_外界大时钟变焦与半速走时_场景参数.mov"], [136762, 137079, "D:/传送门/剪辑/视频/第八节_静止观者与外界红移.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_静止观者与外界红移_场景参数.mov"], [137079, 137356, "D:/传送门/剪辑/视频/第八节_同向过门的方块恢复正常.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_同向过门的方块恢复正常_场景参数.mov"]],start=135268,end=137356;
 var ptr=s.getPlayerPosition().ticks,sel=s.getSelection(),total=Number(s.end),markIn=s.getInPoint(),markOut=s.getOutPoint();
 var tracks=[s.videoTracks[0],s.videoTracks[1]],used=[],added=[],i,j;
 function tm(n){var t=new Time();t.ticks=String(n*T);return t;}
 function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
 function restore(){
   var a=s.getSelection(),k;
   for(k=0;k<a.length;k++)a[k].setSelected(0,0);
   for(k=0;k<sel.length;k++)sel[k].setSelected(1,1);
   s.setPlayerPosition(ptr);
 }
 function preflight(){
   if(jobs.length!==7||jobs[0][0]!==start||jobs[6][1]!==end)throw Error('区间不符');
   var v,n,k;
   for(k=0;k<jobs.length;k++){
     if((k&&jobs[k-1][1]!==jobs[k][0])||jobs[k][0]>=jobs[k][1])throw Error('剪点不连续');
     for(v=0;v<2;v++)if(!File(jobs[k][v+2]).exists)throw Error('缺文件 '+jobs[k][v+2]);
   }
   for(v=0;v<s.videoTracks.numTracks;v++){
    var tr=s.videoTracks[v],cs=tr.clips,matched=false;
    if(v<2&&(tr.isLocked()||tr.isMuted()))throw Error('目标轨道不可用');
    for(n=0;n<cs.numItems;n++){
      var c=cs[n],a=c.start.ticks/T,b=c.end.ticks/T;
      if(b>start&&a<end)throw Error('这段已有画面 V'+(v+1)+' '+c.name);
      if(v<2&&b===start&&a===135042&&!c.disabled&&c.projectItem.getMediaPath()===File(media+(v?'逐帧无损/':'')+'第八节_时空构造结论_双门停留'+(v?'_场景参数.mov':'.mp4')).fsName)matched=true;
    }
    if(v<2&&!matched)throw Error('前镜头位置有变 V'+(v+1));
   }
 }
 function find(path){
  return p.rootItem.findItemsMatchingMediaPath(File(path).fsName,1);
 }
 function gather(){
   var paths=[],k,v;
   for(k=0;k<jobs.length;k++)for(v=0;v<2;v++){
    var f=jobs[k][2+v];if(!find(f).length)paths.push(File(f).fsName);
   }
   if(paths.length)p.importFiles(paths,true,p.rootItem,false);
   for(k=0;k<jobs.length;k++){
    var row=[];
    for(v=0;v<2;v++){
     var path=jobs[k][v+2],found=find(path);
     if(found.length!==1||found[0].isOffline())throw Error('导入失败 '+path);
     var it=found[0],offset=Number(it.getInPoint(1).ticks),span=(Number(it.getOutPoint(1).ticks)-offset)/T;
     if(offset!==0||span!==jobs[k][1]-jobs[k][0])throw Error('区间不符 '+path+' '+offset+' '+span);
     row.push(it);
    }
    used.push(row);
   }
 }
 function place(i,j){
    var tr=tracks[j],job=jobs[i],m=used[i][j];
    tr.overwriteClip(m,tm(job[0]).ticks);
    var cs=tr.clips;
    for(var k=cs.numItems-1;k>=0;k--){
     var c=cs[k],a=c.start.ticks/T;
     if(a<job[0])break;
     if(a===job[0]&&c.projectItem.nodeId===m.nodeId){
       added.push(c);
       if(c.end.ticks/T!==job[1])throw Error('片段长度异常 '+c.name);
       return;
     }
    }
    throw Error('未插入 V'+(j+1)+' '+job[0]);
 }
 preflight();
 var backup=File(dir+'before-live.prproj');
 if(backup.exists)throw Error('已有备份');
 save(); if(!project.copy(backup.fsName))throw Error('无法保存插入前的备份');
 try{
   gather();preflight();
   for(i=0;i<jobs.length;i++)for(j=0;j<2;j++)place(i,j);
   if(Number(s.end)!==total||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列总长或出入点有变');
   restore();save();
 }catch(e){
   for(i=added.length-1;i>=0;i--)added[i].remove(false,false);
   restore();save();throw e;
 }
 return ['saved',added.length,'clips',start,end,'CTI',ptr/T].join(' ');
})()
