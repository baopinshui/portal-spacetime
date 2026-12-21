(function(){
    var s=app.project.activeSequence,pos=s.getPlayerPosition().ticks,T=4233600000,step=new Time();step.ticks=String(T);
    app.enableQE();var q=qe.project.getActiveSequence(),list=[59613,59614,59626,59638,59650,59662,59674,59686,59691,59721,59722];
    try{for(var j=0;j<list.length;j++){
        var t=new Time();t.ticks=String(list[j]*T);
        q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-four-question-ease/pr-'+list[j]+'.png').fsName);
    }}finally{s.setPlayerPosition(pos);}
    return 'Exported review frames';
})();
