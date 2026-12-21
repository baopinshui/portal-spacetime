(function(){
var p=app.project,s=p.activeSequence,F=File('D:/传送门/剪辑/传送门.prproj'),T=4233600000,dir='D:/传送门/tmp/chapter-nine-clock-recall/';
if(!s||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||p.path!==F.fsName||Number(s.timebase)!==T||Number(s.end)!==171098*T)throw Error('请核对主工程与序列');
var jobs=[[0,160260,160711,"D:/传送门/剪辑/视频/第九节_钢块反弹叠化到双门翻转.mp4"],[1,160691,160711,"D:/传送门/剪辑/视频/逐帧无损/第九节_翻转门回清参数.mov"],[2,160260,160707,"D:/传送门/剪辑/视频/第九节_形心参考时钟与和乐双窗回顾.png"]],first=160260,last=160711,sel=s.getSelection(),play=s.getPlayerPosition().ticks,low=s.getInPoint(),high=s.getOutPoint();
var sources=[],added=[],i,v,root='D:/传送门/剪辑/视频/';
function save(){var z=p.save();if(z!==0&&z!==true)throw Error('保存失败');}
function frame(t){return Number(t.ticks)/T;}
function overlaps(v,a,b){
 var list=s.videoTracks[v].clips,rows=[];
 for(var k=list.numItems-1;k>=0;k--){
  var item=list[k];
  if(frame(item.end)<=a)break;
  if(frame(item.start)<b)rows.push(item);
 }
 return rows;
}
function ensure(v,a,b,path,off){
 var arr=overlaps(v,a,b);if(arr.length!==1)throw Error('检查剪点 V'+(v+1)+' '+a+' '+arr.length);
 var u=arr[0];
 if(frame(u.start)!==a||frame(u.end)!==b||frame(u.inPoint)!==off||frame(u.outPoint)!==b-a+off||u.projectItem.getMediaPath()!==File(path).fsName||u.disabled||u.getSpeed()!==1||u.isSpeedReversed())throw Error('素材或剪点有变 '+a+' '+u.name);
 return u;
}
function neighbors(){
 ensure(0,160008,first,root+'第八节_钢块反弹_应力与塑性应变.mp4',0);
 ensure(0,last,161028,root+'第六节_双门复合运动接竖轴翻转.mp4',2973);
 ensure(1,last,161028,root+'v3.3场景参数/102684_第六节_双门复合运动接竖轴翻转_场景参数_4697756b.mov',235);
}
function tm(k){var t=new Time();t.ticks=String(Math.round(k*T));return t;}
var keys=[[0,0],[6,0],[10,1.60522],[14,10.35156],[18,27.52075],[22,50],[26,72.47925],[30,89.64844],[34,98.39478],[38,100],[404,100],[409,98.50191],[414,90.28106],[419,73.97151],[424,52.28568],[429,30.07226],[434,12.37413],[439,2.48634],[443,0.10775],[445,0],[446,0]];
function fade(item){
 var op=null,j;
 for(j=0;j<item.components.numItems;j++){var f=item.components[j];if(f.matchName==='AE.ADBE Opacity'||f.displayName==='不透明度')op=f.properties[0];}
 if(!op)throw Error('找不到不透明度');
 var off=frame(item.inPoint);
 op.setTimeVarying(true);
 for(j=0;j<keys.length;j++){
  var q=tm(off+keys[j][0]);op.addKey(q);op.setValueAtKey(q,keys[j][1],j===keys.length-1);
 }
 for(j=0;j<keys.length;j++)if(Math.abs(op.getValueAtTime(tm(off+keys[j][0]))-keys[j][1])>.05)throw Error('双窗淡化失败');
}
function checkGap(){
 neighbors();
 for(var j=0;j<s.videoTracks.numTracks;j++){
  if(j<3&&(s.videoTracks[j].isLocked()||s.videoTracks[j].isMuted()))throw Error('不可用轨道 V'+(j+1));
  if(overlaps(j,first,last).length)throw Error('已有画面 V'+(j+1));
 }
}
function restore(){
 var items=s.getSelection();
 for(var j=0;j<items.length;j++)items[j].setSelected(0,0);
 for(var j=0;j<sel.length;j++)sel[j].setSelected(1,1);
 s.setPlayerPosition(play);
}
function find(path){return p.rootItem.findItemsMatchingMediaPath(File(path).fsName,1);}
checkGap();
var incoming=[];
for(i=0;i<jobs.length;i++){
 var ff=File(jobs[i][3]);if(!ff.exists)throw Error('缺素材 '+ff.fsName);
 if(!find(ff.fsName).length)incoming.push(ff.fsName);
}
var backup=File(dir+'before-live.prproj');
if(backup.exists)throw Error('已备份');
save();if(!F.copy(backup.fsName)||backup.length!==F.length)throw Error('备份失败');
try{
 if(incoming.length)p.importFiles(incoming,true,p.rootItem,false);
 for(i=0;i<jobs.length;i++){
   var row=jobs[i],src=find(row[3]);
   if(src.length!==1||src[0].isOffline())throw Error('导入失败 '+row[3]);
   var off=frame(src[0].getInPoint(1)),dur=row[2]-row[1];
   if(i===2)src[0].setOutPoint(tm(off+dur).seconds,1);
   if(Math.abs(frame(src[0].getOutPoint(1))-off-dur)>(i===2?3:0))throw Error('不符合素材帧数 '+row[3]);
   sources.push(src[0]);
 }
 checkGap();
 for(i=0;i<jobs.length;i++){
   var row=jobs[i];
   s.videoTracks[row[0]].overwriteClip(sources[i],String(row[1]*T));
   var cur=overlaps(row[0],row[1],row[2]);
   if(cur.length===1&&cur[0].projectItem.nodeId===sources[i].nodeId)added.push(cur[0]);
   if(i===2){
     if(added.length!==3)throw Error('前景插入失败');
     var png=added[2];
     if(frame(png.end)!==row[2])png.end=tm(row[2]);
     if(frame(png.start)!==row[1]||frame(png.end)!==row[2]||png.disabled)throw Error('前景区间不符');
     fade(png);
   }else ensure(row[0],row[1],row[2],row[3],0);
 }
 if(added.length!==3||s.getInPoint()!==low||s.getOutPoint()!==high||Number(s.end)!==171098*T)throw Error('序列边界变动');
 neighbors();
 restore();save();
}catch(err){
 for(var k=added.length-1;k>=0;k--)added[k].remove(false,false);
 restore();throw err;
}
return ['saved',added.length,'clips',first,last,'CTI',play/T].join(' ');
})()
