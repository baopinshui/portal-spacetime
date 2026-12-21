(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[38669,38681,38693,38724];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/clock-wave-colorhold/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(38653*T));return frames.join(',');
})();

