(function(){
    var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
    app.enableQE();var q=qe.project.getActiveSequence(),pos=s.getPlayerPosition().ticks;
    var list=[111662,111663,111679,111723,111888,111889,112016,112106,112165];
    try{
        for(var i=0;i<list.length;i++){
            var t=new Time();t.ticks=String(list[i]*T);s.setPlayerPosition(t.ticks);$.sleep(200);
            q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-seven-dust-overview/PR-'+list[i]+'.png').fsName);
        }
    }finally{s.setPlayerPosition(pos);}
    return list.join(',');
})()
