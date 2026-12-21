(function(){
 var root='D:/传送门/',dir=root+'tmp/chapter-seven-material-flight/',media=root+'剪辑/视频/',project=File(root+'剪辑/传送门.prproj'),backup=File(dir+'before.prproj'),p=app.project,s=p.activeSequence,T=4233600000;
 if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==project.fsName||backup.exists)throw Error('工程、序列或备份状态有变');
 var changes=[[107400,107826,'第六节_从问号描边拉远回到构造原则_双门静止镜头环绕.mp4','第六节_双门竖直环绕与俯冲准备.mp4'],[107826,108551,'第七节_凝胶断面推进与应力标题.mp4','第七节_俯冲切入与材料坐标标题.mp4']];
 var addStart=108551,addEnd=108907,fresh=File(media+'第七节_凝胶飞远与回望空门.mp4'),work=[],done=[],pos=s.getPlayerPosition().ticks,placed=null;
 function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
 function at(k){var clips=s.videoTracks[0].clips;for(var n=0;n<clips.numItems;n++)if(clips[n].start.ticks/T===k)return clips[n];return null;}
 for(var j=0;j<changes.length;j++){var row=changes[j],old=File(media+row[2]),f=File(media+row[3]),c=at(row[0]),uses=0;
    if(!f.exists||!c||c.end.ticks/T!==row[1]||c.inPoint.ticks/T!==0||c.outPoint.ticks/T!==row[1]-row[0]||!c.projectItem||c.projectItem.getMediaPath()!==old.fsName||!c.projectItem.canChangeMediaPath())throw Error('片段有变 '+row[2]);
    for(var si=0;si<p.sequences.numSequences;si++){var seq=p.sequences[si];for(var v=0;v<seq.videoTracks.numTracks;v++){var cs=seq.videoTracks[v].clips;for(var n=0;n<cs.numItems;n++){if(cs[n].projectItem&&cs[n].projectItem.nodeId===c.projectItem.nodeId)uses++;}}}
    if(uses!==1)throw Error('素材被其它片段共用');work.push([c,c.projectItem,old,f,row,c.name,c.projectItem.name]);
 }
 for(v=0;v<s.videoTracks.numTracks;v++){var items=s.videoTracks[v].clips;for(n=0;n<items.numItems;n++)if(items[n].start.ticks/T<addEnd&&items[n].end.ticks/T>addStart)throw Error('后续时间段已有画面 '+items[n].name);}
 if(!fresh.exists)throw Error('缺少方块飞远片段');save();if(!project.copy(backup.fsName))throw Error('备份失败');
 try{
    var match=p.rootItem.findItemsMatchingMediaPath(fresh.fsName,1);if(!match.length){p.importFiles([fresh.fsName],true,p.rootItem,false);match=p.rootItem.findItemsMatchingMediaPath(fresh.fsName,1);}
    if(match.length!==1||Number(match[0].getInPoint(1).ticks)!==0||Number(match[0].getOutPoint(1).ticks)/T!==addEnd-addStart)throw Error('后续素材时长不匹配');
    for(j=0;j<work.length;j++){var z=work[j],it=z[1];done.push(z);it.changeMediaPath(z[3].fsName,true);
      if(it.getMediaPath()!==z[3].fsName||it.getOutPoint(1).ticks/T!==z[4][1]-z[4][0]||z[0].end.ticks/T!==z[4][1])throw Error('重连校验失败');
      it.name=z[4][3];if(z[5]===z[4][2])z[0].name=z[4][3];
    }
    s.videoTracks[0].overwriteClip(match[0],String(addStart*T));placed=at(addStart);
    if(!placed||placed.projectItem.nodeId!==match[0].nodeId||placed.end.ticks/T!==addEnd)throw Error('后续片段写入失败');
    s.setPlayerPosition(pos);save();
 }catch(e){if(placed&&placed.projectItem.nodeId===match[0].nodeId)placed.remove(false,false);for(j=done.length-1;j>=0;j--){z=done[j];z[1].changeMediaPath(z[2].fsName,true);z[1].name=z[6];z[0].name=z[5];}s.setPlayerPosition(pos);save();throw e;}
 return 'Replaced two shots, appended '+addStart+'..'+addEnd+'; playhead '+pos/T;
})();
