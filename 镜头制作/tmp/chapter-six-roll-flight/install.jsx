(function(){
 var root='D:/传送门/',T=4233600000,a=96269,b=96985,e=97354,p=app.project,s=p.activeSequence;
 var project=File(root+'剪辑/传送门.prproj'),backup=File(root+'tmp/chapter-six-roll-flight/before.prproj');
 function file(name){return File(root+'剪辑/视频/'+name);}
 var old=file('第六节_A门正面停止翻转与匀速滚转.mp4'),first=file('第六节_滚转时起飞与法向穿过A门.mp4'),last=file('第六节_沿法向远离并回望B门.mp4');
 var firstName='第六节_滚转时起飞与法向穿过A门.mp4';
 function at(tr,k){for(var i=0;i<tr.clips.numItems;i++)if(tr.clips[i].start.ticks/T===k)return tr.clips[i];return null;}
 function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
 function tm(ticks){var t=new Time();t.ticks=String(ticks);return t;}
 if(!s||s.name!=='传送门'||s.timebase!=T||p.path!==project.fsName)throw Error('工程不符');
 var tr=s.videoTracks[0],bg=at(tr,a),card=at(s.videoTracks[1],a-24),uses=0;
 if(!bg||bg.end.ticks/T!==b||!card||card.end.ticks/T!==b||card.projectItem.getMediaPath()!==file('第六节_滚转门的守恒律化简.mov').fsName)throw Error('原剪辑点有变');
 if(bg.projectItem.getMediaPath()!==old.fsName||!bg.projectItem.canChangeMediaPath()||!first.exists||!last.exists||backup.exists)throw Error('素材或备份状态有变');
 var src=bg.projectItem,itName=src.name,clipName=bg.name,op=card.components[0].properties[0];
 if(card.components[0].matchName!=='AE.ADBE Opacity'||op.isTimeVarying()||op.getValue()!==100)throw Error('公式透明度已有修改');
 for(var q=0;q<p.sequences.numSequences;q++){var sq=p.sequences[q];for(var v=0;v<sq.videoTracks.numTracks;v++){
   var t=sq.videoTracks[v];for(var j=0;j<t.clips.numItems;j++){var c=t.clips[j];
    if(c.projectItem&&c.projectItem.nodeId===src.nodeId)uses++;
    if(sq.sequenceID===s.sequenceID&&c.start.ticks/T<e&&c.end.ticks/T>b)throw Error('后句已有画面');
   }
 }}
 if(uses!==1)throw Error('原素材使用次数 '+uses);
 var pos=s.getPlayerPosition().ticks,joined=null,changed=false,keysSet=false;
 save();if(!project.copy(backup.fsName))throw Error('备份失败');
 var items=p.rootItem.findItemsMatchingMediaPath(last.fsName,1);if(!items.length){p.importFiles([last.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(last.fsName,1);}
 if(items.length!==1||(Number(items[0].getOutPoint(1).ticks)-Number(items[0].getInPoint(1).ticks))/T!==e-b)throw Error('回望镜头帧数不符');
 try{
   src.changeMediaPath(first.fsName,true);changed=true;
   if(src.getMediaPath()!==first.fsName||src.getOutPoint(1).ticks/T!==b-a||bg.end.ticks/T!==b)throw Error('重连失败');
   src.name=firstName;if(clipName===itName)bg.name=firstName;
   tr.overwriteClip(items[0],String(b*T));joined=at(tr,b);
   if(!joined||joined.projectItem.nodeId!==items[0].nodeId||joined.end.ticks/T!==e)throw Error('衔接失败');
   var off=Number(card.inPoint.ticks),len=(Number(card.end.ticks)-Number(card.start.ticks))/T;
   var fade=[[0,100],[len-15,100],[len-12,94],[len-8,50],[len-4,6],[len-1,0]];
   op.setTimeVarying(true);keysSet=true;
   for(j=0;j<fade.length;j++){var kt=tm(off+fade[j][0]*T);op.addKey(kt);op.setValueAtKey(kt,fade[j][1],false);}
   s.setPlayerPosition(pos);save();
 }catch(err){
   if(keysSet){op.setTimeVarying(false);op.setValue(100,false);}if(joined)joined.remove(false,false);
   if(changed){src.changeMediaPath(old.fsName,true);src.name=itName;bg.name=clipName;}
   s.setPlayerPosition(pos);save();throw err;
 }
 return 'Saved roll approach, fade and look-back '+a+' '+b+' '+e;
})();
