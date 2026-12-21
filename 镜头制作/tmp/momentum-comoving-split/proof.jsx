(function(){
    app.enableQE();
    var q=qe.project.getActiveSequence(),s=app.project.activeSequence,T=Number(s.timebase);
    function at(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[48153,48191,48246,48274,48337,48409,48477,48552,48623,48682];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(at(frames[i]).getFormatted(at(1),108),File('D:/传送门/tmp/momentum-comoving-split/pr'+frames[i]+'.png').fsName);
    return frames.join(',');
})();
