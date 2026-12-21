(function(){
 var w='D:/传送门/tmp/rim-video-repair/',base='D:/传送门/剪辑/视频/',dest=base+'门框修复/';
 var p=app.project,s=p.activeSequence,pr=File('D:/传送门/剪辑/传送门.prproj'),names=["第四节_双门运动假设与度规问号.mp4", "第四节_门内外路径比较地面钟.mp4", "第四节_门内外路径_左右竖分屏.mp4", "第四节_殴打直觉_竖分屏盖香蕉.mp4", "第四节_B门经过_横向俯视定格_弱反光.png", "第四节_和乐定义_叠化到螺线管桌面.mp4", "第四节_重提原题_双门慢镜背景与快退.mp4", "第四节_双门共速_连续缓运镜.mp4", "第四节_双门分屏滑入_恢复频移.mp4", "第四节_双门与纸面性质对照_频移.mp4", "第四节_A门双钟_频移与连续环绕.mp4", "第四节_A门双钟_持续环绕.mp4", "第四节_时间机器_环绕回撤与归位.mp4", "第四节_时间机器_侧后归位表盘稳定.mp4", "第四节_时间机器_侧后接续表盘稳定.mp4", "第四节_侧视尺缩与0.95c共速悬停.mp4", "第四节_门的手性切换与静态观者移位.mp4", "第四节_钟面手性_连续推拉.mp4", "第四节_地面箭头_平缓俯视.mp4", "第四节_再穿门看地面复原.mp4", "第四节_前视与拼接滚转.mp4", "第四节_撤出回望与旋门立柱.mp4", "第四节_立柱正视与棋盘方块出射.mp4", "第四节_三种出射_渐慢至静止.mp4", "第五节_地面标题与高空横移切换.mp4", "第五节_双门boost与嵌入构造实体门分屏.mp4"],changes=[],done=[],T=4233600000;
 if(!p||p.path!==pr.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('活动工程不符');
 function save(){var result=p.save();if(result!==0&&result!==true)throw Error('PR 保存失败 '+result);}
 function tracks(){
  var r=[];
  for(var k=0;k<p.sequences.numSequences;k++){var seq=p.sequences[k];for(var typ=0;typ<2;typ++){
   var tracks=typ?seq.audioTracks:seq.videoTracks;
   for(var t=0;t<tracks.numTracks;t++){var clips=tracks[t].clips;
    for(var j=0;j<clips.numItems;j++){var c=clips[j];r.push([k,typ,t,c.nodeId,c.start.ticks,c.end.ticks,c.inPoint.ticks,c.outPoint.ticks].join('/'));}
   }
  }}return r.join('|');
 }
 for(var i=0;i<names.length;i++){
   var old=File(base+names[i]).fsName,fresh=File(dest+names[i]);if(!fresh.exists)throw Error('文件缺失 '+fresh.fsName);
   var items=p.rootItem.findItemsMatchingMediaPath(old,1),live={};
   for(var n=0;n<s.videoTracks.numTracks;n++){
    var clips=s.videoTracks[n].clips;for(var j=0;j<clips.numItems;j++){var c=clips[j];if(c.projectItem.getMediaPath()===old)live[c.projectItem.nodeId]=true;}
   }
   var ct=0;for(var j=0;j<items.length;j++)if(live[items[j].nodeId]){if(!items[j].canChangeMediaPath())throw Error('无法替换 '+old);changes.push([items[j],old,fresh.fsName]);ct++;}
   if(!ct)throw Error('素材未在当前序列中找到 '+old);
 }
 var before=tracks(),pos=s.getPlayerPosition().ticks;save();var b=File(w+'before-install.prproj');if(b.exists||!pr.copy(b.fsName))throw Error('工程快照写入失败');
 try{
  for(var i=0;i<changes.length;i++){var ch=changes[i];ch[0].changeMediaPath(ch[2],true);if(ch[0].getMediaPath()!==ch[2])throw Error('重链失败 '+ch[2]);done.push(ch);}
  if(tracks()!==before)throw Error('剪辑点发生变化');
  s.setPlayerPosition(pos);save();
 }catch(e){for(var j=done.length-1;j>=0;j--)done[j][0].changeMediaPath(done[j][1],true);s.setPlayerPosition(pos);save();throw e;}
 return 'RELINKED '+done.length+' / '+names.length+'; same edit points, playhead '+pos;
})()