(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var samples=[133716, 133717, 133724, 133735, 133741, 133757, 133774, 133793, 133807, 133825, 133851, 133861, 133874, 133903, 133909, 133910, 133916, 133961, 134024, 134025, 134028, 134032, 134033, 134067, 134094, 134098, 134144, 134161, 134164, 134165, 134166, 134167];try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String(samples[j]*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-eight-fall-eye/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 return 'PROOF '+pos;})();

