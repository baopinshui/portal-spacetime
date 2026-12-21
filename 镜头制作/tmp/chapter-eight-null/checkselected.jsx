(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var samples=[132291, 132292, 132442, 132657, 132737, 132802, 132896, 132897, 132958, 132969, 132970, 132971, 132972, 132973, 133076, 133077, 133078, 133079, 133137, 133138, 133213, 133214, 133323, 133573, 133585, 133598, 133716];try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String(samples[j]*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-eight-null/selected/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 return 'PROOF '+pos;})();

