(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[44715, 44847, 44980, 45112, 45244, 45377, 45444, 45508];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/overhead-b-pass/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(45112*T));return frames.join(',');
})();

