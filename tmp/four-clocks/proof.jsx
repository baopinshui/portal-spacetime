(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[39174, 40289, 40579, 40719, 41009, 41349, 41468, 41536];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/four-clocks/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(41509*T));return frames.join(',');
})();

