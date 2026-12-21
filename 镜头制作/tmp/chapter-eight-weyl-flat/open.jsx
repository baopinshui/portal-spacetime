(function(){
 var F=File('D:/传送门/剪辑/传送门.prproj'),file=File('D:/传送门/tmp/chapter-eight-weyl-flat/position.txt'),T=4233600000;
 app.openDocument(F.fsName,true,true,true,true);
 var p=app.project,s=p.activeSequence;
 if(p.path!==F.fsName||!s||s.name!=='传送门')throw Error('reload failed');
 file.open('r');var pos=file.read();file.close();s.setPlayerPosition(pos);
 var r=[s.name,Number(s.end)/T,s.getPlayerPosition().ticks/T,s.getInPoint(),s.getOutPoint()];
 for(var v=0;v<s.videoTracks.numTracks;v++)r.push('V'+(v+1)+':'+s.videoTracks[v].clips.numItems);
 return 'REOPEN '+r.join('|');
})()