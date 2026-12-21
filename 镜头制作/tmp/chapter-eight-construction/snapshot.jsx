(function(){
var p=app.project,s=p.activeSequence,T=4233600000,d='D:/传送门/tmp/chapter-eight-construction/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1')throw Error('wrong project');
var r=[s.getPlayerPosition().ticks/T,s.end/T],old=File(p.path),saved=File(d+'before-disk.prproj'),live=File(d+'initial-live.prproj');
if(saved.exists||live.exists||!old.copy(saved.fsName)) throw Error('backup failed');
var a=p.save(); if((a!==0&&a!==true)||!old.copy(live.fsName))throw Error('live snapshot failed');
var tr=s.videoTracks[2];
for(var i=0;i<tr.clips.numItems;i++){var c=tr.clips[i]; if(c.start.ticks/T===73048){
var op=c.components[0].properties[0],keys=op.getKeys();
for(var k=0;k<keys.length;k++){r.push([keys[k].ticks/T,keys[k].ticks/T-c.inPoint.ticks/T,op.getValueAtKey(keys[k])]);}
}}
return r.join('\n');})()
