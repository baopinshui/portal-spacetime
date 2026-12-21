(function(){
    var p=app.project,s=p.activeSequence,T=4233600000;
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('目标不符');
    var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
    var frames=[62445,62488,62650,62791,62839,62840];
    try{for(var i=0;i<frames.length;i++){var t=new Time();t.ticks=String(frames[i]*T);
        q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-five-andrew-pdf/pr-'+frames[i]+'.png').fsName);}}
    finally{s.setPlayerPosition(pos);}
    return 'PROOF '+frames.length;
})();
