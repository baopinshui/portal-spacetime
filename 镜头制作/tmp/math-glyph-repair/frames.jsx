(function(){
 var s=app.project.activeSequence,T=4233600000;
 if(!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('序列不符');
 app.enableQE();var q=qe.project.getActiveSequence(),dir='D:/传送门/tmp/math-glyph-repair/';
 var phase=File(dir+'relinked.json').exists?'after':'before';
 function time(k){var t=new Time();t.ticks=String(k*T);return t;}
 var frames=[112260,112682,113420,113966,114460,115380,117320];
 for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File(dir+phase+'-'+frames[i]+'.png').fsName);
 return phase;
})()
