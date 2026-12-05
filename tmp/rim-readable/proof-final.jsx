(function(){
    var s=app.project.activeSequence,T=Number(s.timebase);
    app.enableQE();var q=qe.project.getActiveSequence();
    function time(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[31119,31120,31132,31144,31227,31426,31427,31428];
    for(var i=0;i<frames.length;i++){
        var f=frames[i];
        q.exportFramePNG(time(f).getFormatted(time(1),108),
                        File('D:/传送门/tmp/rim-readable/final'+f+'.png').fsName);
    }
    s.setPlayerPosition(String(31144*T));
    return frames.join(',');
})();


