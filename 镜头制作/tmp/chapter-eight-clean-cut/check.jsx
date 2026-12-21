(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var samples=[134286, 134287, 134319, 134426, 134538, 134539, 134620, 134624, 134747, 134791, 134815, 134868, 134894, 134895];try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String(samples[j]*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-eight-clean-cut/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 return 'PROOF '+pos;})();

