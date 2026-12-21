(function(){
 var F=File('D:/传送门/剪辑/传送门.prproj'),file=File('D:/传送门/tmp/chapter-eight-fall-eye/slow/position.txt');
 app.openDocument(F.fsName,true,true,true,true);
 var p=app.project,s=p.activeSequence;
 if(p.path!==F.fsName||!s||s.name!=='传送门')throw Error('reload failed');
 file.open('r');var pos=file.read();file.close();s.setPlayerPosition(pos);
 return ['REOPEN',s.name,Number(s.end)/4233600000,s.getPlayerPosition().ticks,s.getInPoint(),s.getOutPoint()].join('|');
})()
