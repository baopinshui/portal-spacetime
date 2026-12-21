(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[106027, 106028, 106198, 106303, 106447, 106448, 106648, 106928, 107128, 107268, 107333, 107343, 107344, 107345, 107399];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    s.setPlayerPosition(t.ticks);$.sleep(180);q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-six-blue-end/program/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

