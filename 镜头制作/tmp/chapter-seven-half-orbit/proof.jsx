(function(){var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;try{var frames=[108569,108570,108571,108572,108573,108631,108656,108716,108803,108926];for(var i=0;i<frames.length;i++){var t=new Time();t.ticks=String(frames[i]*T);s.setPlayerPosition(t.ticks);$.sleep(220);q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-seven-half-orbit/PR-'+frames[i]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}return 'ok'})()


