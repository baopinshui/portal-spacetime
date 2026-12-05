(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[40589, 40617, 40638, 40663, 40716, 40835, 40878, 40913];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/four-clocks-dolly/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(40577*T));return frames.join(',');
})();

