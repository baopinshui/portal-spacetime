(function(){
 var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
 app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
 try{var frames=[84592, 84593, 84644, 84682, 84701, 84805, 84806, 84908, 85021, 85039, 85053, 85070, 85092, 85174, 85175, 85278, 85333, 85410, 85443, 85478];for(var i=0;i<frames.length;i++){
    var t=new Time();t.ticks=String(frames[i]*T);
    q.exportFramePNG(t.getFormatted(step,108),File('C:/Users/bcy00/AppData/Local/Temp/portal-ch6-light-approach/program/pr-'+frames[i]+'.png').fsName);
 }}finally{s.setPlayerPosition(pos);}
 return 'Frames exported';
})();

