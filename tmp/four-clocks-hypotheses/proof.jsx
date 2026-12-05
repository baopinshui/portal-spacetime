(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[41537, 41652, 41870, 42010, 42222, 42299, 42428, 42720];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/four-clocks-hypotheses/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(41537*T));return frames.join(',');
})();

