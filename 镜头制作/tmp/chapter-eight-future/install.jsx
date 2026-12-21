(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-future/',media='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj');
 if(!s||p.path!==project.fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('请确认主序列');
 var all=[[137556, 138136, "D:/传送门/剪辑/视频/第八节_双门中点逆时针环绕一周_减速转向.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_双门中点逆时针环绕一周_场景参数.mov"], [138136, 138318, "D:/传送门/剪辑/视频/第八节_从B穿出的小门_变焦特写.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_从B穿出的小门_变焦特写_场景参数.mov"], [138318, 138635, "D:/传送门/剪辑/视频/第八节_尺度和乐_跟门回转.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_尺度和乐_跟门回转_场景参数.mov"], [138635, 138965, "D:/传送门/剪辑/视频/第八节_看向A_红移包裹的黑区.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_看向A_红移包裹的黑区_场景参数.mov"]],old=[137556, 138136, "D:/传送门/剪辑/视频/第八节_双门中点逆时针环绕一周_束缚态黑区.mp4", "D:/传送门/剪辑/视频/逐帧无损/第八节_双门中点逆时针环绕一周_场景参数.mov"],jobs=all.slice(1),start=138136,end=138965;
 var oldFile=File(old[2]),newFile=File(all[0][2]),tail,originalBin,originalName,linked=false;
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
   if(jobs.length!==3||jobs[0][0]!==start||jobs[2][1]!==end||old[0]!==137556||old[1]!==start||all[0][3]!==old[3]||!newFile.exists||!oldFile.exists)throw Error('区间不符');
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
      if(v<2&&b===start&&a===137556&&!c.disabled&&c.projectItem.getMediaPath()===File(old[2+v]).fsName&&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===580){
        matched=true;if(v===0)tail=c;
      }
    }
    if(v<2&&!matched)throw Error('前镜头位置有变 V'+(v+1));
   }
 }
 function checkUses(){
   var uses=0;
   for(var q=0;q<p.sequences.numSequences;q++){
    var ts=p.sequences[q].videoTracks;
    for(var v=0;v<ts.numTracks;v++){
     var cs=ts[v].clips;
     for(var n=0;n<cs.numItems;n++){
      var it=cs[n].projectItem;
      if(it&&it.getMediaPath()===oldFile.fsName)uses++;
     }
    }
   }
   if(uses!==1||!tail.projectItem.canChangeMediaPath())throw Error('上一镜素材的引用有变');
   originalBin=tail.projectItem.name;originalName=tail.name;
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
 preflight();checkUses();
 var backup=File(dir+'before-live.prproj');
 if(backup.exists)throw Error('已有备份');
 save(); if(!project.copy(backup.fsName))throw Error('无法保存插入前的备份');
 try{
   gather();preflight();
   var it=tail.projectItem;linked=true;it.changeMediaPath(newFile.fsName,true);
   if(it.isOffline()||it.getMediaPath()!==newFile.fsName||it.getInPoint(1).ticks/T!==0||it.getOutPoint(1).ticks/T!==580||tail.end.ticks/T!==start)throw Error('上一镜重连失败');
   var oldLabel=old[2].split('/').pop(),newLabel=all[0][2].split('/').pop();
   if(originalBin===oldLabel)it.name=newLabel;
   if(originalName===oldLabel)tail.name=newLabel;
   for(i=0;i<jobs.length;i++)for(j=0;j<2;j++)place(i,j);
   if(Number(s.end)!==total||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列总长或出入点有变');
   restore();save();
 }catch(e){
   for(i=added.length-1;i>=0;i--)added[i].remove(false,false);
   if(linked){
     tail.projectItem.changeMediaPath(oldFile.fsName,true);tail.projectItem.name=originalBin;tail.name=originalName;
   }
   restore();save();throw e;
 }
 return ['saved relink +',added.length,'clips',start,end,'CTI',ptr/T].join(' ');
})()
