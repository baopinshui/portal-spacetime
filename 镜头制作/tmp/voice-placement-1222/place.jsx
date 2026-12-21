(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/voice-placement-1222/',root='D:/传送门/剪辑/念白/';
if(!s||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==T||Number(s.end)!==169411*T)throw Error('project changed');
var f=File(dir+'map.json');f.encoding='UTF8';f.open('r');var rows=eval('('+f.read()+')');f.close();
var files=[],items=[],j,i,k,tr,t,ptr=s.getPlayerPosition().ticks,sel=s.getSelection(),tracks=s.audioTracks;
for(j=0;j<2;j++){tr=tracks[j];if(tr.isMuted()||tr.isLocked())throw Error('track unavailable');}
for(i=0;i<rows.length;i++){
 var a=rows[i],file=File(root+a[1]);if(!file.exists)throw Error(file.fsName);
 files.push(file.fsName);
}
function save(){var ret=p.save();if(ret!==0&&ret!==true)throw Error('save');}
function hits(i){return p.rootItem.findItemsMatchingMediaPath(files[i],1);}

f=File(dir+'plan.json');f.open('r');var plan=eval('('+f.read()+')');f.close();
for(i=0;i<files.length;i++){
 var h=hits(i);if(h.length!==1||h[0].isOffline()||Number(h[0].getInPoint(2).ticks)!==0)throw Error('source '+i);
 items.push(h[0]);
}
function check(n){
 var q=plan[n],cc=tracks[q[3]].clips;
 for(var l=0;l<cc.numItems;l++){
  var c=cc[l];if(c.projectItem.nodeId!==items[n].nodeId)continue;
  var v=[c.start.ticks/T,c.inPoint.ticks/T,c.end.ticks/T];
  if(v[0]!==q[1]||v[1]!==q[2]||Math.abs(v[2]-q[4])>1.01||c.disabled)throw Error('timing '+q[0]+' '+v);
  return true;
 }return false;
}
function restore(){
 var z=s.getSelection();for(var l=0;l<z.length;l++)z[l].setSelected(0,0);
 for(l=0;l<sel.length;l++)sel[l].setSelected(1,1);
 s.setPlayerPosition(ptr);
}
var report=[];
for(i=0;i<files.length;i++){
 var q=plan[i]; if(check(i))continue;
 tr=tracks[q[3]];
 for(k=0;k<tr.clips.numItems;k++){var clip=tr.clips[k];if(clip.start.ticks/T<q[4]&&clip.end.ticks/T>q[1])throw Error('occupied '+i);}
 var src=items[i];
 try{
  if(q[2]){src.setInPoint(String(q[2]*T),2);if(src.getInPoint(2).ticks/T!==q[2])throw Error('in '+src.getInPoint(2).ticks/T);}
  tr.overwriteClip(src,String(q[1]*T));
 }finally{if(q[2])src.clearInPoint(2);}
 if(!check(i))throw Error('missing '+q[0]);
}
for(i=0;i<files.length;i++)if(!check(i))throw Error('verify '+i);
if(Number(s.end)!==169411*T)throw Error('duration');
restore();save();return [tracks[0].clips.numItems,tracks[1].clips.numItems,s.end/T,s.getPlayerPosition().ticks/T].join(' ');})()
