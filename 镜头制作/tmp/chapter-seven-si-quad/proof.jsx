(function () {
    app.enableQE();
    var seq=app.project.activeSequence, q=qe.project.getActiveSequence(), ticks=Number(seq.timebase);
    function time(n){var t=new Time();t.ticks=String(ticks*n);return t;}
    var samples=[114152,114153,114196,114267,114316,114337,114631,114810,114930];
    for(var i=0;i<samples.length;i++){
        var f=File('D:/传送门/tmp/chapter-seven-si-quad/PR-'+samples[i]+'.png');
        q.exportFramePNG(time(samples[i]).getFormatted(time(1),108),f.fsName);
        for(var k=0;k<50&&!f.exists;k++)$.sleep(100);
        if(!f.exists)throw Error('导帧未完成 '+samples[i]);
    }
    return samples.join(',');
})()
