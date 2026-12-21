(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[43812, 43837, 43879, 43978, 44058, 44124, 44196, 44462];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/path-comparison/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(43812*T));return frames.join(',');
})();

