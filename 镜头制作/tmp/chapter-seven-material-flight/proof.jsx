(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[107782,107825,107826,107918,108290,108319,108329,108339,108550,108551,108655,108711,108823,108906];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    s.setPlayerPosition(t.ticks);$.sleep(180);q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-seven-material-flight/program/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

