(function(){
    app.enableQE();
    var q=qe.project.getActiveSequence(),s=app.project.activeSequence,T=Number(s.timebase);
    function at(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[46013,46098,46189,46288,46400,46454,46510,46673,46711];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(at(frames[i]).getFormatted(at(1),108),File('D:/传送门/tmp/desk-ab-packets/pr'+frames[i]+'.png').fsName);
    return frames.join(',');
})();
