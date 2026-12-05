(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,pr=File('D:/传送门/剪辑/传送门.prproj');
 if(!p||p.path!==pr.fsName||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('活动工程不符');
 var found=[],left=null,right=null,first='第四节_立柱正视与棋盘方块出射.mp4',next='第五节_地面标题与双门标识.mp4';
 for(var h=0;h<s.videoTracks.numTracks;h++)for(var i=0;i<s.videoTracks[h].clips.numItems;i++){
  var c=s.videoTracks[h].clips[i];var name=File(c.projectItem.getMediaPath()).displayName,a=c.start.ticks/T,b=c.end.ticks/T;
  if(a>60600||b<59100)continue;
  found.push([h,a,b,c.inPoint.ticks/T,c.outPoint.ticks/T,name].join(' | '));
  if(h===0&&name===first)left=c;
  if(h===0&&name===next)right=c;
 }
 if(!left||!right)throw Error(found.join('\n'));
 var status=p.save();if((status!==true&&status!==0)||!pr.copy('D:/传送门/tmp/chapter-four-question-hold/before.prproj'))throw Error('备份失败');
 return found.join('\n')+'\nGap '+left.end.ticks/T+' .. '+right.start.ticks/T+', playhead '+s.getPlayerPosition().ticks/T;
})();
