(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[97353, 97354, 97404, 97458, 97545, 97709, 97763, 97894, 97974, 98056, 98181, 98301, 98404, 98491, 98492, 98542, 98604, 98716, 98821, 98959, 99058, 99108, 99214, 99298];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/thin-crossing-repair/program/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

