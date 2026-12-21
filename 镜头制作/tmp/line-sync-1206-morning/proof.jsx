(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[100765, 100766, 101018, 101387, 101678, 102047, 102273, 102642, 102919, 103236, 103579, 103714, 103953, 104269, 104599, 104799, 105142, 105511, 105854, 106132, 106514, 106923, 107226, 107374];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/line-sync-1206-morning/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

