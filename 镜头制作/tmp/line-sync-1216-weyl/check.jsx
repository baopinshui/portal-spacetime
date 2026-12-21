(function(){var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||Number(s.end)!==168176*T)throw Error('工程不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var samples=[54857,120689,122742,122743,123764,124280,125170,125171,125418,127836,128331,128332,128375,128383,134263,135279,138652,141571,145734,146117,147100,147394,147395,158851,160175,162269,162270,167125,167958],report=[],bad=0;
 for(var v=0;v<s.videoTracks.numTracks;v++){var tr=s.videoTracks[v],cl=tr.clips;for(var i=0;i<cl.numItems;i++){
 var c=cl[i];if(c.end.ticks/T>122743){if(c.projectItem.isOffline())bad++;report.push([v+1,c.name,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T].join('|'));}}}
 var out=File('D:/传送门/tmp/line-sync-1216-weyl/verified-track.txt');out.encoding='UTF8';out.open('w');out.write(report.join('\n'));out.close();
 try{for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String(samples[j]*T);q.exportFramePNG(tm.getFormatted(step,108),File('D:/传送门/tmp/line-sync-1216-weyl/pr-'+samples[j]+'.png').fsName);}}finally{s.setPlayerPosition(pos);}
 return 'PROOF '+pos/T+' moved='+report.length+' offline='+bad+' frames='+samples.length;})()