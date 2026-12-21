(function(){var s=app.project.activeSequence,T=Number(s.timebase);if(s.name!="传送门")throw Error("wrong sequence");app.enableQE();var q=qe.project.getActiveSequence();function time(n){var t=new Time();t.ticks=String(n*T);return t;}var frames=[26294,26566,26675,26755,26835];for(var i=0;i<frames.length;i++){var n=frames[i];q.exportFramePNG(time(n).getFormatted(time(1),108),File("D:/传送门/tmp/rim-8192/pr"+n+".png").fsName);}return frames.length;})();


