(function(){
var dir='D:/传送门/tmp/flip-fade-1218/',jobs=$.evalFile(File(dir+'jobs.jsxinc')),proj=File('D:/传送门/剪辑/传送门.prproj');
var p=app.project,s=p.activeSequence,T=4233600000;
if(!s||p.path!==proj.fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T||s.videoTracks[0].isLocked())throw Error('工程或时间线有变');
var items=s.videoTracks[0].clips,refs={},work=[],msg=[];
function frame(x){return Number(x.ticks)/T;}
function fits(c,x,off){
 return c&&frame(c.start)===x[1]&&frame(c.end)===x[2]&&frame(c.inPoint)===off&&frame(c.outPoint)===off+x[2]-x[1]&&!c.disabled&&c.getSpeed()===1&&!c.isSpeedReversed();
}
function locate(x){
 var l=0,h=s.videoTracks[0].clips.numItems;
 while(l<h){
  var m=(l+h)>>1,c=s.videoTracks[0].clips[m],a=frame(c.start);
  if(a===x[1])return c;
  if(a<x[1])l=m+1;else h=m;
 }
 return null;
}
for(var i=0;i<jobs.length;i++){
 var x=jobs[i],c=locate(x),a=File(x[4]),b=File(x[5]);
 if(!fits(c,x,x[3])||!c.projectItem||c.projectItem.getMediaPath()!==a.fsName)throw Error('请核对剪点 '+x[0]+' '+a.fsName);
 var u=c.projectItem;
 refs[u.nodeId]=0;
 work.push({x:x,src:a,dst:b,c:c,it:u,bin:u.name,track:c.name,selected:c.isSelected(),node:u.nodeId});
}
for(var q=0;q<p.sequences.numSequences;q++){
 var sq=p.sequences[q];
 for(var v=0;v<sq.videoTracks.numTracks;v++){
   var list=sq.videoTracks[v].clips;
   for(var j=0;j<list.numItems;j++){
    var it=list[j].projectItem;
    if(it&&refs[it.nodeId]!==undefined)refs[it.nodeId]++;
   }
 }
}
for(var i=0;i<work.length;i++){
 var e=work[i],j=e.x[0],m=e.c.components;
 e.edit=(j===422||refs[e.node]!==1||!e.it.canChangeMediaPath());
 if(e.edit||m.numItems>3){
  var fx=[];
  for(var t=0;t<m.numItems;t++)fx.push(m[t].displayName);
  msg.push(j+' '+refs[e.node]+' '+fx.join(',')+' '+e.it.getInPoint(1).ticks/T+' '+e.it.getOutPoint(1).ticks/T);
 }
}
if(work.length!==44||s.videoTracks[0].isMuted())throw Error('目标数量或轨道状态错误');
var total=s.end,ptr=s.getPlayerPosition().ticks,sel=s.getSelection(),markIn=s.getInPoint(),markOut=s.getOutPoint(),num=items.numItems;
var need=[],incoming=[],touched=[],placed=[];
function save(){var x=p.save();if(x!==0&&x!==true)throw Error('主工程未保存');}
function find(f){return p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
function time(k){var t=new Time();t.ticks=String(Math.round(k*T));return t;}
function restore(){
 var curr=s.getSelection();
 for(var i=0;i<curr.length;i++)curr[i].setSelected(0,0);
 for(var j=0;j<sel.length;j++){try{sel[j].setSelected(1,0);}catch(er){}}
 for(var j=0;j<need.length;j++){var e=need[j];if(e.selected)locate(e.x).setSelected(1,1);}
 if(s.getPlayerPosition().ticks!==ptr)s.setPlayerPosition(ptr);
}
function verify(e,off){
 var c=locate(e.x);
 if(!fits(c,e.x,off)||c.projectItem.getMediaPath()!==e.dst.fsName||c.projectItem.isOffline())throw Error('重连后区间不符 '+e.x[0]);
}
for(var i=0;i<work.length;i++){
 var e=work[i],j=e.x[0];
 if(!e.dst.exists||!e.src.exists)throw Error('素材文件不存在 '+j);
 if(e.edit){
  if(j!==422)throw Error('有新的多重引用 '+j);
  if(j===422){
   var bl=e.c.components[2].properties[0],keys=bl.getKeys();
   if(bl.getValueAtTime(e.c.inPoint)!==0||bl.getValueAtTime(e.c.outPoint)!==0)throw Error('翻转镜头模糊发生变化');
   for(var k=0;k<keys.length;k++)if(frame(keys[k])>=e.x[3]&&frame(keys[k])<e.x[3]+e.x[2]-e.x[1])throw Error('翻转镜头增加了关键帧');
  }
  if(!find(e.dst).length)incoming.push(e.dst.fsName);
  need.push(e);
 }else{
   if(frame(e.it.getInPoint(1))!==0||frame(e.it.getOutPoint(1))!==(j===345?265:e.x[2]-e.x[1]))throw Error('素材出入点异常 '+j);
 }
}
if(need.length!==1)throw Error('需局部替换的剪辑数有变');
var stamp=String(new Date().getTime()),disk=File(dir+'before-disk-'+stamp+'.prproj'),live=File(dir+'before-live-'+stamp+'.prproj');
if(!proj.copy(disk.fsName))throw Error('磁盘备份失败');
save();
if(!proj.copy(live.fsName)||live.length!==proj.length)throw Error('实时备份失败');
try{
 if(incoming.length)p.importFiles(incoming,true,p.rootItem,false);
 for(var i=0;i<need.length;i++){
  var e=need[i],a=find(e.dst);
  if(a.length!==1||a[0].isOffline()||frame(a[0].getInPoint(1))!==0||frame(a[0].getOutPoint(1))!==e.x[2]-e.x[1])throw Error('导入检查失败 '+e.x[0]);
  e.fresh=a[0];
 }
 for(var i=0;i<work.length;i++){
  var e=work[i];if(e.edit)continue;
  touched.push(e);e.it.changeMediaPath(e.dst.fsName,true);
  if(e.bin===File.decode(e.src.name))e.it.name=File.decode(e.dst.name);
  if(e.track===File.decode(e.src.name))e.c.name=File.decode(e.dst.name);
  verify(e,0);
 }
 for(var i=0;i<need.length;i++){
  var e=need[i];
  s.videoTracks[0].overwriteClip(e.fresh,String(e.x[1]*T));
  placed.push(e);verify(e,0);
 }
 if(Number(s.end)!==Number(total)||items.numItems!==num||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列边界或标记改变');
 for(var i=0;i<work.length;i++){
  verify(work[i],0);
  if(!work[i].edit&&find(work[i].src).length)throw Error('原素材还有引用 '+work[i].x[0]);
 }
 restore();save();
}catch(err){
 for(var i=placed.length-1;i>=0;i--){
  var e=placed[i],it=e.it,off=e.x[3];
  if(off)it.setInPoint(time(off).seconds,1);else it.setOutPoint(time(e.x[2]-e.x[1]).seconds,1);
  if(frame(it.getOutPoint(1))-frame(it.getInPoint(1))===e.x[2]-e.x[1])s.videoTracks[0].overwriteClip(it,String(e.x[1]*T));
  if(off)it.clearInPoint(1);else it.clearOutPoint(1);
 }
 for(var i=touched.length-1;i>=0;i--){
  var e=touched[i];e.it.changeMediaPath(e.src.fsName,true);e.it.name=e.bin;
  var c=locate(e.x);if(c)c.name=e.track;
 }
 restore();
 throw Error(err+' 备份 '+live.fsName);
}
return ['Updated',touched.length,'local',placed.length,'total',total/T,'backup',live.fsName].join(' ');
})()
