(function(){
    app.enableQE();
    var q=qe.project.getActiveSequence(),s=app.project.activeSequence,T=Number(s.timebase);
    function at(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[48152,48153,48160,48183,48225,48270,48318,48339,48461,48641,48682];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(at(frames[i]).getFormatted(at(1),108),File('D:/传送门/tmp/momentum-comoving-continuous/pr'+frames[i]+'.png').fsName);
    return frames.join(',');
})();
