(function(){
    var s=app.project.activeSequence,T=4233600000,pos=s.getPlayerPosition().ticks,step=new Time();
    step.ticks=String(T);app.enableQE();var q=qe.project.getActiveSequence();
    var samples=[59650,59651,59686,59721,59722];
    try{
        for(var j=0;j<samples.length;j++){
            var tm=new Time();tm.ticks=String(samples[j]*T);
            q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-four-question-hold/pr-'+samples[j]+'.png').fsName);
        }
    }finally{s.setPlayerPosition(pos);}
    return 'Exported '+samples.join(', ');
})();
