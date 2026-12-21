(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,k=110934;
    if(!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('序列不符');
    var t=new Time(),step=new Time(),pos=s.getPlayerPosition().ticks,rows=[];
    t.ticks=String(k*T);step.ticks=String(T);
    for(var j=0;j<s.videoTracks.numTracks;j++){
        var c=s.videoTracks[j].clips;
        for(var i=0;i<c.numItems;i++)if(c[i].start.ticks/T<=k&&c[i].end.ticks/T>k)rows.push([j,c[i].name,c[i].start.ticks/T,c[i].end.ticks/T]);
    }
    app.enableQE();
    try{
        s.setPlayerPosition(t.ticks);$.sleep(300);
        qe.project.getActiveSequence().exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-seven-parameter-sample/base.png').fsName);
    }finally{s.setPlayerPosition(pos);}
    return rows.join('|');
})()
