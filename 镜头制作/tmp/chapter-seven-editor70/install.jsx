(function(){
 var D='D:/传送门/',w=D+'tmp/chapter-seven-editor70/',media=D+'剪辑/视频/',p=app.project,s=p.activeSequence,T=4233600000,track=s.videoTracks[0],project=File(D+'剪辑/传送门.prproj'),backup=File(w+'before.prproj');
 if(!s||s.name!=='传送门'||p.path!==project.fsName||Number(s.timebase)!==T||backup.exists)throw Error('工程或备份状态有变');
 var info=File(w+'edits.json');info.encoding='UTF-8';if(!info.open('r'))throw Error('无法读取素材表');var rows=eval('('+info.read()+')');info.close();
 function at(frame){for(var n=0;n<track.clips.numItems;n++){var c=track.clips[n];if(c.start.ticks/T===frame)return c;}return null;}
 function verify(c,row,path,speed){if(!c||c.projectItem.getMediaPath()!==path||c.start.ticks/T!==row[0]||c.end.ticks/T!==row[1]||c.inPoint.ticks/T!==0||c.outPoint.ticks/T!==row[1]-row[0]||Math.abs(c.getSpeed()-speed)>1e-8||c.isSpeedReversed())throw Error('素材或剪点已变 '+row[0]);}
 var play=s.getPlayerPosition().ticks,refs=[],i,first=File(media+rows[0][3]);
 for(i=0;i<rows.length;i++){
   var r=rows[i],src=File(media+r[2]),dst=File(media+r[3]),c=at(r[0]);verify(c,r,src.fsName,i===0?.7:1);if(!dst.exists)throw Error('文件缺失 '+r[3]);
   if(i>0){var uses=0;for(var q=0;q<p.sequences.numSequences;q++){var st=p.sequences[q].videoTracks;for(var v=0;v<st.numTracks;v++){var cs=st[v].clips;for(var n=0;n<cs.numItems;n++){if(cs[n].projectItem&&cs[n].projectItem.nodeId===c.projectItem.nodeId)uses++;}}}if(uses!==1||!c.projectItem.canChangeMediaPath())throw Error('素材引用情况有变 '+r[2]);}
   refs.push({clip:c,old:src.fsName,fresh:dst.fsName,selected:c.isSelected(),cname:c.name,iname:c.projectItem.name});
 }
 function save(){var result=p.save();if(result!==0&&result!==true)throw Error('工程保存失败');}
 save();if(!project.copy(backup.fsName))throw Error('未能备份手调工程');
 var items=p.rootItem.findItemsMatchingMediaPath(first.fsName,1);if(!items.length){p.importFiles([first.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(first.fsName,1);}if(items.length!==1||Number(items[0].getInPoint(1).ticks)!==0||items[0].getOutPoint(1).ticks/T!==67)throw Error('新慢镜时长不符');
 var modified=[];
 try {
   for(i=1;i<rows.length;i++){var item=refs[i],c=item.clip;modified.push(i);c.projectItem.changeMediaPath(item.fresh,true);verify(c,rows[i],item.fresh,1);c.projectItem.name=rows[i][3];if(item.cname===rows[i][2])c.name=rows[i][3];}
   track.overwriteClip(items[0],String(rows[0][0]*T));var f=at(rows[0][0]);verify(f,rows[0],first.fsName,1);f.setSelected(refs[0].selected,false);
   for(i=0;i<rows.length;i++)verify(at(rows[i][0]),rows[i],refs[i].fresh,1);
   s.setPlayerPosition(play);save();
 }catch(e){for(var j=modified.length-1;j>=0;j--){var old=refs[modified[j]],cc=old.clip;cc.projectItem.changeMediaPath(old.old,true);cc.projectItem.name=old.iname;cc.name=old.cname;}throw Error(e+' 手动版本已备份于 '+backup.fsName);}
 return '67 + 103 + 237 frames at 60 fps, player '+s.getPlayerPosition().ticks/T;
})()
