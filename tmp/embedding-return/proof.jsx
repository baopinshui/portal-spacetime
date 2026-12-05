(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[33021,33022,33037,33052,33082,33112,33166,33365,33538];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(time(frames[i]).getFormatted(time(1),108),File('D:/传送门/tmp/embedding-return/pr'+frames[i]+'.png').fsName);
    s.setPlayerPosition(String(33166*T));return frames.join(',');
})();
