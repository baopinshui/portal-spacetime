(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,q,step=new Time();step.ticks=String(T);
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('目标不符');
    app.enableQE();q=qe.project.getActiveSequence();
    var pos=s.getPlayerPosition().ticks,frames=[-1,0,264,265,350,387,416,465,520,530,585,665,729];
    try{for(var j=0;j<frames.length;j++){
        var t=new Time();t.ticks=String((63856+frames[j])*T);
        q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-five-flat-exterior/pr-'+frames[j]+'.png').fsName);
    }}finally{s.setPlayerPosition(pos);}
    return 'PROOF '+frames.length+' '+pos/T;
})();
