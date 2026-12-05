(function(){
    var p=app.project,s=p.activeSequence,T=4233600000;
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门')throw Error('工程不符');
    var cut=62445,frames=[-1,0,12,23,42,620,1362,1386,1401,1410];
    var dir=Folder('D:/传送门/tmp/chapter-five-orbit-blur');
    var prefix=File(dir.fsName+'/before.prproj').exists?'after':'before';
    var pos=s.getPlayerPosition().ticks,step=new Time();step.ticks=String(T);
    app.enableQE();var q=qe.project.getActiveSequence();
    try{
        for(var j=0;j<frames.length;j++){
            var moment=new Time();moment.ticks=String((cut+frames[j])*T);
            q.exportFramePNG(moment.getFormatted(step,108),File(dir.fsName+'/'+prefix+'-'+frames[j]+'.png').fsName);
        }
    }finally{s.setPlayerPosition(pos);}
    return prefix+' '+frames.length;
})();
