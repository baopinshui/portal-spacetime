(function(){
    var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
    if(!s||s.name!=='传送门'||app.project.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('序列不符');
    app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
    var frames=[265,363,416,515,535,550];
    try{
        for(var i=0;i<frames.length;i++){
            var t=new Time();t.ticks=String((63856+frames[i])*T);
            q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-five-mark-placement/pr-'+frames[i]+'.png').fsName);
        }
    }finally{s.setPlayerPosition(pos);}
    return 'CHECK '+frames.length+' '+pos/T;
})();
