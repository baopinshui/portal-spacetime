(function(){
 var p=app.project,s=p.activeSequence,F=File('D:/传送门/剪辑/传送门.prproj'),T=4233600000;
 if(p.path!==F.fsName||!s||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('different project');
 var f=File('D:/传送门/tmp/after-4005-sync/live-items.tsv'),n=0;
 f.encoding='UTF8';if(!f.open('w'))throw Error('write'); 
 try {
 for(var v=0;v<s.videoTracks.numTracks;v++){
   var clips=s.videoTracks[v].clips;
   for(var i=clips.numItems-1;i>=0;i--){
      var it=clips[i];if(Number(it.end.ticks)<=144300*T)break;
      f.writeln([v+1,it.start.ticks,it.end.ticks,it.inPoint.ticks,it.outPoint.ticks,it.name,it.projectItem.isOffline()?'offline':'online'].join('\t'));n++;
   }
 }
 }finally{f.close()}
 return 'V1-V6: '+n;
})()
