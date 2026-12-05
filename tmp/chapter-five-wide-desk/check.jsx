(function(){
var p=app.project,s=p.activeSequence;app.enableQE();var q=qe.project.getActiveSequence(),tm=new Time(),step=new Time(),dir=Folder('D:/传送门/tmp/chapter-five-wide-desk/');
step.ticks='4233600000';tm.ticks=String(60580*4233600000);var a=s.getPlayerPosition().ticks;s.setPlayerPosition(tm.ticks);$.sleep(450);
var f=File(dir.fsName+'/wide-paper-proof.png'), tc=tm.getFormatted(step,108);
var res=q.exportFramePNG(tc,f.fsName);
return [s.name,q.name,tc,s.getPlayerPosition().ticks,a,res,f.exists].join('|');
})()
