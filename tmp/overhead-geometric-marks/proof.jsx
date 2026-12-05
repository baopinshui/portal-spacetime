(function(){
    app.enableQE();
    var q=qe.project.getActiveSequence(),s=app.project.activeSequence,T=Number(s.timebase);
    function at(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[44727,44804,45014,45169,45269,45397,45455,45508];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(at(frames[i]).getFormatted(at(1),108),File('D:/传送门/tmp/overhead-geometric-marks/pr'+frames[i]+'.png').fsName);
    return frames.join(',');
})();
