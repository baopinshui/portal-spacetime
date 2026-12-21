(function(){var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;try{var frames=[108926,108927,109035,109335,109403,109404,110694,110695,110784,110844,110884,110955,111123,111370,111437];for(var i=0;i<frames.length;i++){var t=new Time();t.ticks=String(frames[i]*T);s.setPlayerPosition(t.ticks);$.sleep(220);q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-seven-dust-right/PR-'+frames[i]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}return 'ok'})()


