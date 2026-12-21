(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[82046, 82159, 82260, 82305, 82312, 82319, 82320, 82328, 82354, 82396, 82447, 82483, 82484, 82500, 82507, 82551, 82600, 82640, 82641, 82642, 82704, 82706];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File('C:/Users/bcy00/AppData/Local/Temp/portal-ch6-unhurried-passage/proof/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

