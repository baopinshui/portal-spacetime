(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[42779, 42824, 43120, 43167, 43225, 43297, 43530, 43811];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/ground-clock-paths/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(43297*T));return frames.join(',');
})();

