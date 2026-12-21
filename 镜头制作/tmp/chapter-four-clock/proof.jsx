(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[38329, 38434, 38634, 38679, 38706, 38810, 38995, 39174];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/chapter-four-clock/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(38645*T));return frames.join(',');
})();

