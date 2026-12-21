(function(){app.enableQE();var s=app.project.activeSequence,q=qe.project.getActiveSequence(),T=Number(s.timebase);function time(n){var t=new Time();t.ticks=String(n*T);return t;}
var f=113900,path=File('D:/传送门/tmp/chapter-seven-exit-five/双机位俯视出射_PR实帧.png');
return q.exportFramePNG(time(f).getFormatted(time(1),108),path.fsName);})()
