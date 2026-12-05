(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[44463, 44476, 44499, 44534, 44594, 44630, 44685, 44714];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/intuition-banana-vertical/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(44534*T));return frames.join(',');
})();

