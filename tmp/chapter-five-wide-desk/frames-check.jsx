(function(){
var s=app.project.activeSequence;app.enableQE();var q=qe.project.getActiveSequence(),tm=new Time(),step=new Time(),dir=Folder('D:/传送门/tmp/chapter-five-wide-desk/'),T=4233600000,log=[];
step.ticks=String(T);
for(var j=0;j<4;j++){var k=[60329,60435,60579,60580][j];tm.ticks=String(k*T);var tc=tm.getFormatted(step,108),plain='wide-test'+k+'.png',f=File(dir.fsName+'/'+plain);
log.push([tc,q.exportFramePNG(tc,f.fsName),f.exists,q.CTI.timecode].join(' '));}return log.join('|')+' io '+s.getInPoint()+' '+s.getOutPoint();
})()
