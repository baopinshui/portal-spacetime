(function(){var p=app.project,s=p.activeSequence,T=4233600000;
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
var p0=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
var frames=[610,1200,1750,11690,48640,62445,62650,62839,62840];var details=[];
try{for(var i=0;i<frames.length;i++){var f=frames[i],a=new Time();a.ticks=String(f*T);q.exportFramePNG(a.getFormatted(step,108),File('D:/传送门/tmp/chapter-five-andrew-pdf/ref-'+f+'.png').fsName);
  for(var h=0;h<2;h++){var clips=s.videoTracks[h].clips;for(var j=0;j<clips.numItems;j++){var c=clips[j];if(c.start.ticks/T>f||c.end.ticks/T<=f)continue;
  var s0=[];for(var k=0;k<c.components.numItems;k++){var comp=c.components[k];s0.push(comp.matchName);
  if(comp.matchName==='AE.ADBE Motion'){var local=new Time();local.ticks=String(Number(c.inPoint.ticks)+(f-c.start.ticks/T)*T);s0.push(comp.properties[0].getValueAtTime(local),comp.properties[1].getValueAtTime(local));}}
  details.push([f,h,c.name,s0.join(' ')].join('/'));}}
}}finally{s.setPlayerPosition(p0);}return details.join(' | ');})();
