(function(){var s=app.project.activeSequence,T=4233600000; var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),one=new Time();one.ticks=String(T);
 for(var i=0;i<4;i++){var t=new Time();t.ticks=String((53452+[1600,2171,2333,2644][i])*T);q.exportFramePNG(t.getFormatted(one,108),File('D:/传送门/tmp/time-machine-original-framing/before'+i+'.png').fsName);}
 s.setPlayerPosition(pos);return 'read current sequence';
})()
