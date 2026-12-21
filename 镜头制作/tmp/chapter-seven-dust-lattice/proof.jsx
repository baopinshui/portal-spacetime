(function(){var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;try{var frames=[108926,108927,108985,109055,109120,109200,109275,109350,109403];for(var i=0;i<frames.length;i++){var t=new Time();t.ticks=String(frames[i]*T);s.setPlayerPosition(t.ticks);$.sleep(220);q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-seven-dust-lattice/PR-'+frames[i]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}return 'ok'})()


