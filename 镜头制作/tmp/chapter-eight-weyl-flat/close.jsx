(function(){
 var p=app.project,s=p.activeSequence,F=File('D:/传送门/剪辑/传送门.prproj'),T=4233600000;
 if(p.path!==F.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||Number(s.end)!==168438*T)throw Error('project changed');
 var nums=[372,171,49,6,2,3];for(var v=0;v<nums.length;v++)if(s.videoTracks[v].clips.numItems!==nums[v])throw Error('video changed');
 var savePos=File('D:/传送门/tmp/chapter-eight-weyl-flat/position.txt');if(!savePos.open('w'))throw Error('save cursor');savePos.write(s.getPlayerPosition().ticks);savePos.close();
 var result=p.save();if(result!==true&&result!==0)throw Error('save failed '+result);
 p.closeDocument(0,0);
 return "CLOSED "+savePos.fsName;
})()