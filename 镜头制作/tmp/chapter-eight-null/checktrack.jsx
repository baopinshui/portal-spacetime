(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var samples=[132896, 132897, 132941, 132972, 133134, 133137, 133138, 133165, 133171, 133172, 133186, 133190, 133191, 133197, 133200, 133201, 133206, 133207, 133211, 133212, 133213, 133214, 133219, 133220, 133230, 133248, 133259, 133276, 133284, 133328, 133426, 133427];try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String(samples[j]*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-eight-null/tracking/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 return 'PROOF '+pos;})();

