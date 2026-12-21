(function(){
var p=app.project,s=p.activeSequence,T=4233600000,d='D:/传送门/tmp/chapter-eight-holonomy/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('wrong project');
var pos=s.getPlayerPosition().ticks,r=[pos/T,s.end/T,s.getInPoint(),s.getOutPoint(),s.sequenceID]; 
for(var mode=0;mode<2;mode++){var tracks=mode?s.audioTracks:s.videoTracks;
for(var v=0;v<tracks.numTracks;v++){var tr=tracks[v],cl=tr.clips;
for(var i=0;i<cl.numItems;i++){var c=cl[i];if(c.end.ticks/T>127670&&c.start.ticks/T<130327)r.push([(mode?'A':'V')+(v+1),c.name,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T,c.disabled,c.projectItem.getMediaPath(),c.isSelected()]);}}}
app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
var fr=[128401,128402,128403,128404,128405,128406,128407,128408,128409,128410,128411,128412,128413,128414,128415,128416,128417,128418,128419,128420,128421,128422,128423,128424,128425,128426,128427,128428,128429,128430,128431,128432,128433,128434,128636,128637,128638,128639];try{for(var k=0;k<fr.length;k++){var t=new Time();t.ticks=String(fr[k]*T);q.exportFramePNG(t.getFormatted(step,108),File(d+'bd-'+fr[k]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
return r.join('\n');})()