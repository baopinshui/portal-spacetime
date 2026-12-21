(function(){
 app.enableQE(); var s=app.project.activeSequence, q=qe.project.getActiveSequence(),T=Number(s.timebase);
 function time(n){var t=new Time();t.ticks=String(n*T);return t;}
 if(s.name!=='传送门'||T!==4233600000)throw Error('序列或帧率已改变');
 var frames=[29765,33122,43998,53880,94780,113450,113580,113900], dir='D:/传送门/tmp/side-label-current/';
 for(var i=0;i<frames.length;i++){
   var f=File(dir+'frame-'+frames[i]+'.png');
   q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),f.fsName);
   for(var j=0;j<30&&!f.exists;j++)$.sleep(90);
 }
 return s.name+'|'+frames.length;
})()
