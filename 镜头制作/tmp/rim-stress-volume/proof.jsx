(function(){var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();function time(n){var t=new Time();t.ticks=String(n*T);return t;}var frames=[29660,29688,29722,29782,29858,29970,30075];for(var i=0;i<frames.length;i++){var f=frames[i];q.exportFramePNG(time(f).getFormatted(time(1),108),File("D:/传送门/tmp/rim-stress-volume/pr"+f+".png").fsName);}return frames.join(",");})();


