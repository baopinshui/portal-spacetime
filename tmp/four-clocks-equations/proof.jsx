(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[40254, 40503, 40670, 40800, 41280, 41406, 41450, 41530];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/four-clocks-equations/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(41450*T));return frames.join(',');
})();

