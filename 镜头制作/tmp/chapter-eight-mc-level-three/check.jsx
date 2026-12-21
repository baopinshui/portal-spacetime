(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var samples=[123755,123756,123796,123894,124000,124058,124059,124145,124213,124254,124271,124272];try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String(samples[j]*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/chapter-eight-mc-level-three/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 var entries=[]; for(var v=0;v<s.videoTracks.numTracks;v++){var cl=s.videoTracks[v].clips;
for(var i=0;i<cl.numItems;i++){var c=cl[i];if(c.end.ticks/T>122743&&c.start.ticks/T<124615)entries.push([v+1,c.name,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T,c.projectItem.isOffline()]);}}
return 'PROOF '+pos/T+' '+entries.join(' / ');})();

