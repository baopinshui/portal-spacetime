(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[39174, 39359, 39509, 39679, 39879, 40289, 41009, 41536];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/clock-decimal-carry/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(39509*T));return frames.join(',');
})();

