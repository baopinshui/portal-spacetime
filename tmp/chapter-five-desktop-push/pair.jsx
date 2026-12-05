(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,base='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj');
 var prev=File(base+'第五节_绿板桌面从右侧推入.mp4'), next=File(base+'第五节_双门随绿板桌面从右侧推入.mp4');
 if(!s || s.name!=='传送门' || p.path!==project.fsName || !next.exists)throw Error('工程或素材有变');
 var matched=null, count=0;
 for(var q=0;q<p.sequences.numSequences;q++){
   var seq=p.sequences[q];for(var v=0;v<seq.videoTracks.numTracks;v++){var tr=seq.videoTracks[v];
   for(var j=0;j<tr.clips.numItems;j++){
     var c=tr.clips[j];if(!c.projectItem||c.projectItem.getMediaPath()!==prev.fsName)continue;
     count++;if(seq.sequenceID===s.sequenceID&&v===0&&c.start.ticks/T===74529&&c.end.ticks/T===74765)matched=c;
   }}
 }
 if(count!==1||!matched||!matched.projectItem.canChangeMediaPath())throw Error('原桌面镜头有变');
 var pos=s.getPlayerPosition().ticks,it=matched.projectItem,oldName=it.name,oldClipName=matched.name;
 try{
   it.changeMediaPath(next.fsName,true);
   if(it.getMediaPath()!==next.fsName||it.getOutPoint(1).ticks/T!==236||matched.end.ticks/T!==74765)throw Error('双门素材校验失败');
   it.name='第五节_双门随绿板桌面从右侧推入.mp4';matched.name=it.name;
   s.setPlayerPosition(pos);var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');
 }catch(e){it.changeMediaPath(prev.fsName,true);it.name=oldName;matched.name=oldClipName;s.setPlayerPosition(pos);p.save();throw e;}
 return 'Paired desk connected '+it.getMediaPath()+' '+pos/T;
})();
