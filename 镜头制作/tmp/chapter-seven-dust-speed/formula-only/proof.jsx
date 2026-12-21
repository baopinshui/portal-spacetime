(function(){var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;try{var frames=[109403, 109404, 109494, 109624, 109724, 109824, 109949, 110194, 110504, 110694];for(var i=0;i<frames.length;i++){var t=new Time();t.ticks=String(frames[i]*T);s.setPlayerPosition(t.ticks);$.sleep(220);q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-seven-dust-speed/formula-only/PR-'+frames[i]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}return 'ok'})()


