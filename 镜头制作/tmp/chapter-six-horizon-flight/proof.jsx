(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[104442,104443,104479,104512,104674,104753,104810,104858,104902,104966,105065,105144];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    s.setPlayerPosition(t.ticks);$.sleep(180);q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-six-horizon-flight/program/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

