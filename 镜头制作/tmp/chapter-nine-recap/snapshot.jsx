(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-nine-recap/';
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==T||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1')throw Error('工程不符');
var r=[Number(s.end)/T,s.getPlayerPosition().ticks/T];
for(var v=0;v<s.videoTracks.numTracks;v++){
 var items=s.videoTracks[v].clips;
 for(var i=0;i<items.numItems;i++){
  var c=items[i],a=Number(c.start.ticks)/T,b=Number(c.end.ticks)/T;
  if(b<143500||a>=146000)continue;
  r.push([v+1,a,b,Number(c.inPoint.ticks)/T,Number(c.outPoint.ticks)/T,c.name,c.getSpeed(),c.projectItem.getMediaPath()].join('|'));
 }
}
var bak=File(dir+'before.prproj');
if(bak.exists)throw Error('backup exists');
var res=p.save();if(res!==0&&res!==true)throw Error('save failed');
if(!File(p.path).copy(bak.fsName)||bak.length!==File(p.path).length)throw Error('copy failed');
return r.join('\n');
})()
