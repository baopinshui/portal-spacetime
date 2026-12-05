(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    q.exportFramePNG(time(45112).getFormatted(time(1),108),File('D:/传送门/tmp/overhead-b-pass/matte-timeline.png').fsName);
    return '45112';
})();