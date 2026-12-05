(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,q,step=new Time();step.ticks=String(T);
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('目标不符');
    app.enableQE();q=qe.project.getActiveSequence();
    var pos=s.getPlayerPosition().ticks,frames=[621,842,895,924,925,1020,1215];
    try{for(var j=0;j<frames.length;j++){
        var t=new Time();t.ticks=String((71188+frames[j])*T);
        q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-five-comoving-charts/seam/pr-'+frames[j]+'.png').fsName);
    }}finally{s.setPlayerPosition(pos);}
    return 'PROOF '+frames.length+' '+pos/T;
})();
