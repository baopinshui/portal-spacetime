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
 e.edit=(j===422||j===345||refs[e.node]!==1||!e.it.canChangeMediaPath());
 if(e.edit||m.numItems>3){
  var fx=[];
  for(var t=0;t<m.numItems;t++)fx.push(m[t].displayName);
  msg.push(j+' '+refs[e.node]+' '+fx.join(',')+' '+e.it.getInPoint(1).ticks/T+' '+e.it.getOutPoint(1).ticks/T);
 }
}
return ['Matched',work.length,'length',s.end/T,'clips',items.numItems,'review',msg.join(' | ')].join(' ');
})()
