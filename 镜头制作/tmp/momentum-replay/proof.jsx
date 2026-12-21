(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[36480, 36660, 37192, 37263, 37470, 37820, 37930, 38085];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/momentum-replay/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(37820*T));return frames.join(',');
})();

