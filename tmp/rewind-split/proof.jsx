(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[35710, 35750, 35790, 35937, 36240, 36290, 36355, 36479];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/rewind-split/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(36240*T));return frames.join(',');
})();

