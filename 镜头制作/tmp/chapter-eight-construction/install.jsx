(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-construction/',media='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj');
 if(!s||p.path!==project.fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('检查主序列');
 var start=134458,hold=135042,end=135268,dur=end-start,old='第八节_绿墙出口匀速收弯直出_渐缓回正',now='第八节_时空构造结论_双门停留';
 var before=[File(media+old+'.mp4'),File(media+'逐帧无损/'+old+'_场景参数.mov')];
 var files=[File(media+now+'.mp4'),File(media+'逐帧无损/'+now+'_场景参数.mov'),File(media+'第八节_不等大非惯性门完整时空构造.png')];
 var tracks=[s.videoTracks[0],s.videoTracks[1],s.videoTracks[2]],items=[],placed=[];
 var ptr=s.getPlayerPosition().ticks,sel=s.getSelection(),total=s.end,markIn=s.getInPoint(),markOut=s.getOutPoint();
 if(total/T!==168729)throw Error('主序列已修改');
 function tm(n){var t=new Time();t.ticks=String(Math.round(n*T));return t;}
 function save(){var a=p.save();if(a!==0&&a!==true)throw Error('无法保存工程');}
 function restore(){
  var selected=s.getSelection(),j;
  for(j=0;j<selected.length;j++)selected[j].setSelected(0,0);
  for(j=0;j<sel.length;j++)sel[j].setSelected(1,1);
  s.setPlayerPosition(ptr);
 }
 function clips(tr,a,b){
    var out=[],cs=tr.clips;
    for(var n=0;n<cs.numItems;n++){var c=cs[n];if(c.start.ticks/T<b&&c.end.ticks/T>a)out.push(c);}
    return out;
 }
 function preflight(){
    for(var j=0;j<3;j++){
       if(!files[j].exists||!tracks[j]||tracks[j].isLocked()||tracks[j].isMuted())throw Error('目标轨道或素材不可用 '+j);
       if(j<2){
          var a=clips(tracks[j],start,hold);
          if(a.length!==1||a[0].disabled||a[0].start.ticks/T!==134317||a[0].end.ticks/T!==hold||a[0].inPoint.ticks/T!==0||a[0].outPoint.ticks/T!==725||a[0].projectItem.getMediaPath()!==before[j].fsName)throw Error('底片已变 '+j);
       }
    }
    for(var v=0;v<s.videoTracks.numTracks;v++){
       if(clips(s.videoTracks[v],v<2?hold:start,end).length)throw Error('工作区间已有其它画面 V'+(v+1));
    }
 }
 function add(file,isPNG){
    var found=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
    if(found.length===0){p.importFiles([file.fsName],true,p.rootItem,false);found=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
    if(found.length!==1||found[0].isOffline())throw Error('无法定位素材 '+file.fsName);
    var m=found[0],offset=Number(m.getInPoint(1).ticks)/T;
    if(isPNG)m.setOutPoint(tm(offset+dur).seconds,1);
    var span=Number(m.getOutPoint(1).ticks)/T-offset;
    if(isPNG?Math.abs(span-dur)>3:span!==(end-hold))throw Error('长度无效 '+span+' '+file.fsName);
    return m;
 }
 function put(j){
    var tr=tracks[j],frame=j===2?start:hold,it=items[j],c;
    tr.overwriteClip(it,tm(frame).ticks);
    var list=clips(tr,frame,end);
    for(var k=0;k<list.length;k++)if(list[k].start.ticks/T===frame&&list[k].projectItem.nodeId===it.nodeId)c=list[k];
    if(!c)throw Error('插入失败 V'+(j+1));
    placed.push(c);
    if(j===2&&c.end.ticks/T!==end)c.end=tm(end);
    if(c.end.ticks/T!==end||c.disabled)throw Error('结束点有变 V'+(j+1));
    return c;
 }
 function fade(c){
    var op=null,j;
    for(j=0;j<c.components.numItems;j++){var m=c.components[j];if(m.matchName==='AE.ADBE Opacity'||m.displayName==='不透明度'||m.displayName==='Opacity')op=m.properties[0];}
    if(!op)throw Error('缺少不透明度属性');
    var off=c.inPoint.ticks/T,last=dur-1,keys=[[0,0],[4,6],[10,50],[16,94],[20,100],[last-24,100],[last-19,94],[last-12,50],[last-5,6],[last,0]];
    op.setTimeVarying(true);
    for(j=0;j<keys.length;j++){var key=keys[j],t=tm(off+key[0]);op.addKey(t);op.setValueAtKey(t,key[1],j===keys.length-1);}
    for(j=0;j<keys.length;j++){var key=keys[j];if(Math.abs(op.getValueAtTime(tm(off+key[0]))-key[1])>.03)throw Error('淡入淡出插入失败');}
 }
 preflight();
 var bak=File(dir+'before-live.prproj');
 if(bak.exists)throw Error('本次操作已经开始');
 save(); if(!project.copy(bak.fsName))throw Error('备份失败');
 try{
    for(var i=0;i<3;i++)items.push(add(files[i],i===2));
    preflight();
    put(0);put(1);fade(put(2));
    if(Number(s.end)!==Number(total)||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列总长或标记变化');
    restore();save();
 }catch(e){
    for(var i=placed.length-1;i>=0;i--)placed[i].remove(false,false);
    restore();save();throw e;
 }
 return ['saved V3',start,end,'V1+2',hold,end,'CTI',ptr/T].join(' ');
})()
