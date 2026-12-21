(function(){
 var dir='D:/传送门/tmp/line-sync-1216-weyl/',F=File(dir+'layout-test.prproj'),main=File('D:/传送门/剪辑/传送门.prproj'),T=4233600000;
 if(app.project.path!==main.fsName||Number(app.project.activeSequence.end)!==168176*T)throw Error('Main sequence changed');
 var pos=app.project.activeSequence.getPlayerPosition().ticks;
 var f=File(dir+'fit-samples.json');f.open('r');var samples=eval('('+f.read()+')');f.close();
 app.openDocument(F.fsName,true,true,true,true);
 var p=app.project,s=p.activeSequence;
 if(p.path!==F.fsName||!s||s.name!=='传送门')throw Error('Test project not active');
 app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 for(var j=0;j<samples.length;j++){var tm=new Time();tm.ticks=String(samples[j][0]*T);q.exportFramePNG(tm.getFormatted(step,108),File(dir+'fit-'+j+'.png').fsName);}
 return 'TEST '+p.path+' '+pos/T+' '+samples.length;
})()