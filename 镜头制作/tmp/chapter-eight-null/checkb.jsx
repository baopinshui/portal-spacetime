(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var samples=[132291, 132292, 132308, 132346, 132372, 132402, 132436, 132457, 132499, 132536, 132537, 132581, 132637, 132704, 132709, 132710, 132739, 132766, 132780, 132802, 132896, 132897, 132957, 132971, 132972, 133042, 133081, 133141, 133196, 133213, 133214, 133289, 133364, 133426, 133427, 133571, 133597, 133716];try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String(samples[j]*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-eight-null/B/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 return 'PROOF '+pos;})();

