(function(){var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;var list=[29672,29723,29765,31880,33122,41440,43031,43310,43998,44532,53880,56225];try{for(var i=0;i<list.length;i++){var t=new Time();t.ticks=String(list[i]*T);s.setPlayerPosition(t.ticks);$.sleep(130);q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/side-label-clearance/PR-'+list[i]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}return list.length;})()



