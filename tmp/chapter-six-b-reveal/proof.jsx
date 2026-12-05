(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[78873, 78874, 78995, 78996, 79144, 79279, 79280, 79383, 79384, 79411, 79424, 79427, 79428, 79439, 79456, 79466, 79467, 79600, 79672, 79673, 79834, 79897];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-six-b-reveal/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

