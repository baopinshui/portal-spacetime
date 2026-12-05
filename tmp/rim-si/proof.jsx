(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);
    app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[31426,31427,31457,31666,32039,32217,32302,32427,33021];
    for(var i=0;i<frames.length;i++){
        var f=frames[i];
        q.exportFramePNG(time(f).getFormatted(time(1),108),
                        File('D:/传送门/tmp/rim-si/pr'+f+'.png').fsName);
    }
    s.setPlayerPosition(String(32217*T));
    return frames.join(',');
})();
