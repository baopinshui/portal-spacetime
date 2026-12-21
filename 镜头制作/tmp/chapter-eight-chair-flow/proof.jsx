(function(){
var p=app.project,s=p.activeSequence,T=4233600000,d='D:/传送门/tmp/chapter-eight-chair-flow/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('wrong project');
var pos=s.getPlayerPosition().ticks,r=[pos/T,s.end/T,s.getInPoint(),s.getOutPoint(),s.sequenceID]; 
for(var mode=0;mode<2;mode++){var tracks=mode?s.audioTracks:s.videoTracks;
for(var v=0;v<tracks.numTracks;v++){var tr=tracks[v],cl=tr.clips;
for(var i=0;i<cl.numItems;i++){var c=cl[i];if(c.end.ticks/T>130200&&c.start.ticks/T<131580)r.push([(mode?'A':'V')+(v+1),c.name,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T,c.disabled,c.projectItem.getMediaPath(),c.isSelected()]);}}}
app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
var fr=[130639,130640,130664,130680,130691,130697,130712,130748,130793,130845,130873,130915,130953,130977,130995,130996];try{for(var k=0;k<fr.length;k++){var t=new Time();t.ticks=String(fr[k]*T);q.exportFramePNG(t.getFormatted(step,108),File(d+'qa-'+fr[k]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
return r.join('\n');})()