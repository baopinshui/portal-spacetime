(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var samples=[129025, 129026, 129046, 129074, 129090, 129117, 129130, 129145, 129157, 129176, 129184, 129206, 129232, 129252, 129280, 129302];try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String(samples[j]*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-eight-pinned-event/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 return 'PROOF '+pos;})();

