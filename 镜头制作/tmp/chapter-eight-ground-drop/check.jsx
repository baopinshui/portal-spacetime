(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var samples=[130696, 130697, 130816, 130864, 130928, 130929, 130962, 131026, 131052, 131067, 131129, 131130, 131139, 131147, 131157, 131171, 131184, 131192, 131193, 131328, 131437, 131444, 131445, 131513, 131607, 131667, 131752, 131787, 131788, 131897, 132010, 132039, 132040, 132147, 132207, 132291];try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String(samples[j]*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-eight-ground-drop/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 return 'PROOF '+pos;})();

