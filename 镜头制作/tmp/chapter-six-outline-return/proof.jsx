(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[107399, 107400, 107412, 107424, 107442, 107458, 107476, 107499, 107536, 107548, 107650, 107825];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    s.setPlayerPosition(t.ticks);$.sleep(180);q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-six-outline-return/program/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

