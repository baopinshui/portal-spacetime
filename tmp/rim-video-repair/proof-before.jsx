(function(){
 var p=app.project,s=p.activeSequence,T=4233600000;if(!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('序列不符');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),unit=new Time();unit.ticks=String(T);
 var frames=[41754, 44882, 48931, 50109, 53142, 56245, 60122, 60258];
 for(var i=0;i<frames.length;i++){var tm=new Time();tm.ticks=String(frames[i]*T);q.exportFramePNG(tm.getFormatted(unit,108),File('D:/传送门/tmp/rim-video-repair/PR-before-'+frames[i]+'.png').fsName);}
 return 'EXPORTED '+frames.length+' / playhead '+pos+' / '+s.getPlayerPosition().ticks;
 })()