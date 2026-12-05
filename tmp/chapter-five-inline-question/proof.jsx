(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,q,step=new Time();step.ticks=String(T);
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('目标不符');
    app.enableQE();q=qe.project.getActiveSequence();
    var pos=s.getPlayerPosition().ticks,frames=[0, 5, 12, 22, 24, 160, 238];
    try{for(var j=0;j<frames.length;j++){
        var t=new Time();t.ticks=String((65805+frames[j])*T);
        q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-five-inline-question/pr-'+frames[j]+'.png').fsName);
    }}finally{s.setPlayerPosition(pos);}
    return 'PROOF '+frames.length+' '+pos/T;
})();
