(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[80531, 80532, 80567, 80603, 80682, 80719, 80817, 80942, 80993, 80994, 81013, 81030, 81051, 81065, 81066, 81074, 81075, 81092, 81152, 81272, 81313, 81314, 81439, 81473, 81492, 81603, 81604, 81672, 81782, 81927];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-six-axis-flight/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

