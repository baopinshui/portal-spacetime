(function(){var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();function time(n){var t=new Time();t.ticks=String(n*T);return t;}var frames=[30883,30884,30925,30994,31085,31144,31160,31190,31227,31426];for(var i=0;i<frames.length;i++){var f=frames[i];q.exportFramePNG(time(f).getFormatted(time(1),108),File("D:/传送门/tmp/rim-limit/pr"+f+".png").fsName);}return frames.join(",");})();




