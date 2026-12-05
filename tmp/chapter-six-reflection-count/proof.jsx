(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[85478, 85479, 85625, 85649, 85717, 85718, 85738, 85739, 85749, 85750, 85759, 85760, 85770, 85771, 85772, 85773, 85780, 85781, 85782, 85783, 85795, 85796, 85797, 85805, 85806, 85810, 85811, 85825, 85826, 85833, 85834, 85837, 85838, 85840, 85841, 85867, 85868, 85869, 85870, 85871, 85886, 85887, 85889, 85890, 85929];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-six-reflection-count/program/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

