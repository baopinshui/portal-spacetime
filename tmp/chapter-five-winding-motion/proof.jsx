(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,q,step=new Time();step.ticks=String(T);
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('目标不符');
    app.enableQE();q=qe.project.getActiveSequence();
    var pos=s.getPlayerPosition().ticks,frames=[-1,0,180,647,839,1038,1341,1561];
    try{for(var j=0;j<frames.length;j++){
        var t=new Time();t.ticks=String((66309+frames[j])*T);
        q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-five-winding-motion/pr-'+frames[j]+'.png').fsName);
    }}finally{s.setPlayerPosition(pos);}
    return 'PROOF '+frames.length+' '+pos/T;
})();
