(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[34022,34250,34423,34599];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/coplanar-boost/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(34475*T));return frames.join(',');
})();

