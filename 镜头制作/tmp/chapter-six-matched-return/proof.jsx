(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[83923, 83948, 83975, 83998, 84056, 84057, 84143, 84144, 84145, 84242, 84243, 84244, 84347, 84348, 84351, 84352, 84353, 84503, 84543, 84581, 84588, 84591, 84592];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File('C:/Users/bcy00/AppData/Local/Temp/portal-ch6-matched-return/program/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

