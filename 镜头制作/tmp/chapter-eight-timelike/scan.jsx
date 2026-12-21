(function(){
var p=app.project,s=p.activeSequence,T=4233600000,d='D:/传送门/tmp/chapter-eight-timelike/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('wrong project');
var pos=s.getPlayerPosition().ticks,r=[pos/T,s.end/T,s.getInPoint(),s.getOutPoint(),s.sequenceID]; 
for(var mode=0;mode<2;mode++){var tracks=mode?s.audioTracks:s.videoTracks;
for(var v=0;v<tracks.numTracks;v++){var tr=tracks[v],cl=tr.clips;
for(var i=0;i<cl.numItems;i++){var c=cl[i];if(c.end.ticks/T>122742&&c.start.ticks/T<168438)r.push([(mode?'A':'V')+(v+1),c.name,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T,c.disabled,c.projectItem.getMediaPath(),c.isSelected()]);}}}
app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
var fr=[123249, 124014, 124443, 124760, 125038, 125290, 125575, 125859, 126078, 126343, 126640, 126931, 127261, 127630, 127980, 128232, 128464, 128743, 129034, 129347, 129612, 129720, 129864, 129865, 130009, 130086, 130166, 130202, 130275, 130433, 130523, 130639, 130751, 130991, 131120, 131487, 131620, 131770, 131935, 132084, 147801, 148004, 148470, 148603, 148675, 148754, 149315, 149515, 149713, 151123, 151729, 151994, 153825, 154635, 155870, 156235, 157034, 157563, 158422, 159770, 159990, 160642, 161345, 161980, 162420];try{for(var k=0;k<fr.length;k++){var t=new Time();t.ticks=String(fr[k]*T);q.exportFramePNG(t.getFormatted(step,108),File(d+'scan-'+fr[k]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
return r.join('\n');})()