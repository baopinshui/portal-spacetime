(function(){
 var p=app.project,s=p.activeSequence,F=File('D:/传送门/剪辑/传送门.prproj');
 if(p.path!==F.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==4233600000||Number(s.end)!==629151062400000)throw Error('project changed');
 var list=s.videoTracks[0].clips;
 if(list.numItems!==309||Number(list[list.numItems-1].end.ticks)!==543890592000000)throw Error('edit changed');
 var savePos=File('D:/传送门/tmp/line-sync-1214-corrections/position.txt');savePos.open('w');savePos.write(s.getPlayerPosition().ticks);savePos.close();
 var result=p.save();if(result!==true&&result!==0)throw Error('save failed '+result);
 p.closeDocument(0,0);
 return "CLOSED";
})()

