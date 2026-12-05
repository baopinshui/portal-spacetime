(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,base='D:/传送门/剪辑/视频/';
 var pr=File('D:/传送门/剪辑/传送门.prproj'),backup=File('D:/传送门/tmp/chapter-five-wide-desk/before.prproj');
 var edits=[['门框修复/第五节_双门boost与桌面双门缓绕_白线分屏','门框修复/第五节_双门boost与桌面全景定距缓绕_白线分屏',60144,60435],
 ['第五节_桌面展开与低空纸面','第五节_桌面全景定距缓绕与低空纸面',60435,60843]];
 if(backup.exists)throw Error('备份已存在');
 if(!p||p.path!==pr.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('活动工程不符');
 var pending=[];
 function stamp(c){return [c.start.ticks,c.end.ticks,c.inPoint.ticks,c.outPoint.ticks].join('/');}
 for(var n=0;n<edits.length;n++){
  var e=edits[n],old=File(base+e[0]+'.mp4'),fresh=File(base+e[1]+'.mp4');
  if(!fresh.exists)throw Error('缺少素材 '+fresh.fsName);
  var match=null,count=0;
  for(var h=0;h<p.sequences.numSequences;h++){
   var seq=p.sequences[h];
   for(var j=0;j<seq.videoTracks.numTracks;j++){
    var clips=seq.videoTracks[j].clips;
    for(var i=0;i<clips.numItems;i++){
     var c=clips[i];
     if(c.projectItem.getMediaPath()===old.fsName){count++;if(seq.sequenceID===s.sequenceID&&j===0)match=c;}
    }
   }
  }
  var len=(e[3]-e[2])*T,wanted=[e[2]*T,e[3]*T,0,len].join('/');
  if(count!==1||!match||stamp(match)!==wanted||!match.projectItem.canChangeMediaPath())throw Error('素材或剪辑点已改变 '+e[0]);
  pending.push({clip:match,media:match.projectItem,old:old.fsName,fresh:fresh.fsName,len:len,wanted:wanted});
 }
 var saved=p.save();if((saved!==true&&saved!==0)||!pr.copy(backup.fsName))throw Error('保存原工程失败');
 var current=s.getPlayerPosition().ticks;
 try{
  for(var i=0;i<pending.length;i++){
   var item=pending[i];item.media.changeMediaPath(item.fresh,true);
   if(item.media.getMediaPath()!==item.fresh||Number(item.media.getOutPoint(1).ticks)!==item.len||stamp(item.clip)!==item.wanted)throw Error('素材替换失败 '+item.fresh);
  }
  s.setPlayerPosition((Number(current)>=60284*T&&Number(current)<60843*T)?current:String(60580*T));saved=p.save();if(saved!==true&&saved!==0)throw Error('保存工程失败');
 }catch(e){
  for(var j=0;j<pending.length;j++){var item=pending[j];if(item.media.getMediaPath()===item.fresh)item.media.changeMediaPath(item.old,true);}
  s.setPlayerPosition(current);p.save();throw e;
 }
 return 'INSTALLED '+pending[0].media.getMediaPath();
})();
