(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var samples=[210,232,240,246,249,250,251,259,267,278,421];try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String((59722+samples[j])*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-five-whip/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 return 'PROOF '+pos;})();

