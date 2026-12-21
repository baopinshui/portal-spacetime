(function(){var s=app.project.activeSequence,T=Number(s.timebase);if(app.project.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门")throw Error("工程不符");var original=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),one=new Time();one.ticks=String(T);for(var i=0;i<7;i++){var n=[53451,53452,53822,54636,55140,55475,55658][i],t=new Time();t.ticks=String(n*T);q.exportFramePNG(t.getFormatted(one,108),File("D:/传送门/tmp/time-machine-pass/cue"+i+".png").fsName);}s.setPlayerPosition(original);return s.getPlayerPosition().ticks;})()


