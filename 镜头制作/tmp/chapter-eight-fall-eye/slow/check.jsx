(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var samples=[133909, 133910, 133924, 133969, 134096, 134137, 134138, 134139, 134140, 134151, 134159, 134167, 134176, 134197, 134214, 134229, 134245, 134265, 134270, 134279, 134284, 134285, 134286, 134287];try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String(samples[j]*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-eight-fall-eye/slow/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 return 'PROOF '+pos;})();

