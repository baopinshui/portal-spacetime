(function(){
 var p=app.project,s=p.activeSequence,F=File('D:/传送门/剪辑/传送门.prproj');
 if(p.path!==F.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==4233600000)throw Error('incorrect project');
 var savePos=File('D:/传送门/tmp/chapter-eight-fall-eye/slow/position.txt');savePos.open('w');savePos.write(s.getPlayerPosition().ticks);savePos.close();
 var result=p.save();if(result!==true&&result!==0)throw Error('save failed '+result);
 p.closeDocument(0,0);
 return "CLOSED";
})()
