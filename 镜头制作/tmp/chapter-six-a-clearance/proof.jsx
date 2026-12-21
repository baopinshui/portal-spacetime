(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[78873, 78874, 78959, 78995, 78996, 79119, 79127, 79133, 79140, 79144, 79148, 79155, 79166, 79176, 79279, 79280, 79349, 79466];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-six-a-clearance/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

