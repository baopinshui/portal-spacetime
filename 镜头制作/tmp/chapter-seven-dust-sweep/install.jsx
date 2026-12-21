(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,lo=109404,cut=110695,hi=111438;
 var root='D:/传送门/',dir=root+'tmp/chapter-seven-dust-sweep/',base=root+'剪辑/视频/';
 var old='第七节_尘埃共速推导绕方块.mp4',prep='第七节_尘埃推导环绕至翻转预位.mp4',flight='第七节_A门扫过相机与尘埃共速出射.mp4',formula='第七节_尘埃出射速度推导_纯公式.mov';
 var proj=File(root+'剪辑/传送门.prproj'),backup=File(dir+'before.prproj');
 if(!s||s.name!=='传送门'||p.path!==proj.fsName||Number(s.timebase)!==T||backup.exists)throw Error('工程状态发生变化');
 var c0=null,c1=null,uses=0;
 function getPath(c){return c.projectItem?c.projectItem.getMediaPath():'';}
 for(var k=0;k<p.sequences.numSequences;k++){
   var seq=p.sequences[k];for(var v=0;v<seq.videoTracks.numTracks;v++){var cs=seq.videoTracks[v].clips;
     for(var j=0;j<cs.numItems;j++){
       var c=cs[j],f=getPath(c),a=Number(c.start.ticks)/T,b=Number(c.end.ticks)/T;
       if(f===File(base+old).fsName)uses++;
       if(seq.sequenceID!==s.sequenceID)continue;
       if(v===0&&a===lo&&b===cut&&f===File(base+old).fsName)c0=c;
       if(v===1&&a===lo&&b===cut&&f===File(base+formula).fsName)c1=c;
       if(a<hi&&b>cut)throw Error('接续区间已有画面 '+c.name);
     }
   }
 }
 if(!c0||!c1||uses!==1||Number(c0.inPoint.ticks)!==0||Number(c0.outPoint.ticks)!==(cut-lo)*T||!c0.projectItem.canChangeMediaPath())throw Error('起点、公式或素材使用情况已改变');
 var aFile=File(base+prep),bFile=File(base+flight);
 if(!aFile.exists||!bFile.exists)throw Error('缺少成片');
 function save(){var ok=p.save();if(ok!==true&&ok!==0)throw Error('保存失败');}
 save();if(!proj.copy(backup.fsName))throw Error('备份失败');
 var found=p.rootItem.findItemsMatchingMediaPath(bFile.fsName,1);
 if(!found.length){p.importFiles([bFile.fsName],true,p.rootItem,false);found=p.rootItem.findItemsMatchingMediaPath(bFile.fsName,1);}
 if(found.length!==1||Number(found[0].getInPoint(1).ticks)!==0||Number(found[0].getOutPoint(1).ticks)!==(hi-cut)*T)throw Error('新模拟素材长度有变');
 var pos=s.getPlayerPosition().ticks,placed=null,it=c0.projectItem,on=it.name,oc=c0.name;
 try{
   it.changeMediaPath(aFile.fsName,true);
   if(it.getMediaPath()!==aFile.fsName||Number(it.getOutPoint(1).ticks)!==(cut-lo)*T||Number(c0.end.ticks)!==cut*T)throw Error('重连预位镜头失败');
   it.name=prep;if(oc===old)c0.name=prep;
   s.videoTracks[0].overwriteClip(found[0],String(cut*T));
   var clips=s.videoTracks[0].clips;
   for(var i=0;i<clips.numItems;i++)if(Number(clips[i].start.ticks)===cut*T&&getPath(clips[i])===bFile.fsName)placed=clips[i];
   if(!placed||Number(placed.end.ticks)!==hi*T)throw Error('新模拟镜头入点或出点不符');
   s.setPlayerPosition(pos);save();
 }catch(err){
   if(placed)placed.remove(false,false);it.changeMediaPath(File(base+old).fsName,true);it.name=on;c0.name=oc;s.setPlayerPosition(pos);save();throw err;
 }
 return '已更新预位与出射 '+lo+' '+cut+' '+hi;
})();
