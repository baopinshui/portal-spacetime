(function(){
    app.enableQE();
    var q=qe.project.getActiveSequence(),s=app.project.activeSequence,T=Number(s.timebase);
    function at(n){var t=new Time();t.ticks=String(n*T);return t;}
    var frames=[45509,45750,45940,46012,46013,46350,46711];
    for(var i=0;i<frames.length;i++)q.exportFramePNG(at(frames[i]).getFormatted(at(1),108),File('D:/传送门/tmp/desk-solenoid/pr'+frames[i]+'.png').fsName);
    return frames.join(',');
})();
