(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-six-question-shift/',media='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj'),backup=File(dir+'before-live.prproj');
 var start=102642,end=103197,files=[media+'第六节_和乐对照顺延至感兴趣.mp4',media+'逐帧无损/第六节_和乐勾叉与感兴趣起句问号.mov'];
 if(!s||p.path!==project.fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T)throw Error('工程有变');
 var pos=s.getPlayerPosition().ticks,total=Number(s.end),markIn=s.getInPoint(),markOut=s.getOutPoint(),tracks=s.videoTracks,i;
 if(backup.exists)throw Error('已有备份');
 function tm(n){var t=new Time();t.ticks=String(n*T);return t;}
 function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
 function at(v,k){var cc=tracks[v].clips;for(var n=0;n<cc.numItems;n++)if(cc[n].start.ticks/T===k)return cc[n];return null;}
 var specs=[[0,99946,102919,0,'第六节_双门复合运动接竖轴翻转.mp4'],[0,102919,103484,148,'第六节_环绕延长与原机位起冲.mp4'],[1,102684,102919,0,'102684_第六节_双门复合运动接竖轴翻转_场景参数_4697756b.mov'],[2,99946,102684,0,'第六节_和乐回顾地面仰看B门.mp4'],[3,100554,102684,0,'第六节_和乐回顾三只圆盘钟.mp4'],[4,100381,102684,0,'第六节_两种和乐的勾叉与问号.mov']];
 var chosen=[],imports=[],trims=[],nFound=0,v,j;
 for(v=0;v<tracks.numTracks;v++){
   if(v<5&&(tracks[v].isLocked()||tracks[v].isMuted()))throw Error('轨道不可用 V'+(v+1));
   var cs=tracks[v].clips;
   for(j=0;j<cs.numItems;j++)if(cs[j].start.ticks/T<end&&cs[j].end.ticks/T>start)nFound++;
 }
 if(nFound!==6)throw Error('范围内有其他片段');
 for(i=0;i<specs.length;i++){
   var r=specs[i],c=at(r[0],r[1]);
   if(!c||c.name!==r[4]||c.end.ticks/T!==r[2]||c.inPoint.ticks/T!==r[3]||c.disabled||c.getSpeed()!==1||c.isSpeedReversed())throw Error('剪点或素材有变 '+r[4]);
   chosen.push(c.isSelected());
   if(i>=3)trims.push(c);
 }
 function find(f){return p.rootItem.findItemsMatchingMediaPath(File(f).fsName,1);}
 var needs=[];
 for(i=0;i<2;i++){
   if(!File(files[i]).exists)throw Error('缺素材');
   if(!find(files[i]).length)needs.push(File(files[i]).fsName);
 }
 save();if(!project.copy(backup.fsName))throw Error('备份失败');
 if(needs.length)p.importFiles(needs,true,p.rootItem,false);
 for(i=0;i<2;i++){
   var list=find(files[i]);if(list.length!==1||list[0].isOffline()||Number(list[0].getInPoint(1).ticks)!==0||list[0].getOutPoint(1).ticks/T!==end-start)throw Error('素材长度或导入异常 '+files[i]);
   imports.push(list[0]);
 }
 try{
   for(i=0;i<trims.length;i++){trims[i].end=tm(start);if(trims[i].end.ticks/T!==start)throw Error('小窗出点 '+i);}
   for(i=0;i<2;i++){
      tracks[i].overwriteClip(imports[i],tm(start).ticks);
      var added=at(i,start);
      if(!added||added.end.ticks/T!==end||added.projectItem.nodeId!==imports[i].nodeId)throw Error('插入异常 V'+(i+1));
   }
   var next=at(0,end);
   if(!next||next.inPoint.ticks/T!==426||next.end.ticks/T!==103484||at(0,99946).end.ticks/T!==start)throw Error('衔接出入点有变');
   if(Number(s.end)!==total||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列时长或标记改变');
   if(chosen[1]){next.setSelected(0,0);at(0,start).setSelected(1,1);}
   if(chosen[2])at(1,start).setSelected(1,1);
   s.setPlayerPosition(pos);save();
 }catch(error){
   p.closeDocument(0,0);app.openDocument(project.fsName,true,true,true,true);app.project.activeSequence.setPlayerPosition(pos);
   throw error;
 }
 return 'SAVED '+start+' '+end+' CTI '+pos/T;
})()
