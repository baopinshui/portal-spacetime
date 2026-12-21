(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[94254, 94255, 94271, 94290, 94320, 94361, 94397, 94422, 94460, 94507, 94545, 94603, 94705, 94706, 94720, 94743, 94855, 95171, 95455, 95822, 96095, 96268];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-six-conservation/program/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

