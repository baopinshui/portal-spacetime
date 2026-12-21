(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,media='D:/传送门/剪辑/视频/',w='D:/传送门/tmp/chapter-seven-exit-five/';
 var cue=113562,full=113598,oldEnd=113958,timing=File(w+'timing.json');timing.encoding='UTF-8';if(!timing.open('r'))throw Error('无法读取时间表');
 var plan=eval('('+timing.read()+')');timing.close();var end=full+plan.frames;
 if(plan.frames-plan.clear!==300||!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('当前工程或时间表有变');
 var edits=[[2,cue,full,full,'第七节_从下上推双机位.mp4','第七节_上推至A门上方俯视分屏.mp4'],[0,full,oldEnd,end,'第七节_双机位重看介质方块出射.mp4','第七节_双机位_A门上方俯看出射.mp4'],[1,full,oldEnd,end,'第七节_双机位介质参数与应力色标.mov','第七节_双机位出门后五秒_参数与应力色标.mov']];
 function frame(t){return Number(t.ticks)/T;}
 function range(v,a,b){var out=[],cs=s.videoTracks[v].clips;for(var i=0;i<cs.numItems;i++){var c=cs[i];if(frame(c.start)<b&&frame(c.end)>a)out.push(c);}return out;}
 function exact(c,a,b,path){return c&&frame(c.start)===a&&frame(c.end)===b&&frame(c.inPoint)===0&&frame(c.outPoint)===b-a&&c.projectItem.getMediaPath()===File(media+path).fsName;}
 function save(){var r=p.save();if(r!==0&&r!==true)throw Error('工程保存失败');}
 var cursor=s.getPlayerPosition().ticks,original=[],replacement=[];
 for(var v=0;v<s.videoTracks.numTracks;v++)if(range(v,oldEnd,end).length)throw Error('延长区间已有画面 V'+(v+1));
 for(var i=0;i<edits.length;i++){var row=edits[i],cs=range(row[0],row[1],row[3]);if(cs.length!==1||!exact(cs[0],row[1],row[2],row[4]))throw Error('原剪点有变 '+row[4]);original.push(cs[0].projectItem);}
 var backup=File(w+'编辑前.prproj');save();if(!backup.exists&&!File(p.path).copy(backup.fsName))throw Error('备份失败');
 for(i=0;i<edits.length;i++){row=edits[i];var f=File(media+row[5]);if(!f.exists)throw Error('缺少 '+row[5]);
   var hits=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);if(!hits.length){if(!p.importFiles([f.fsName],true,p.rootItem,false))throw Error('导入失败');hits=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
   if(hits.length!==1||frame(hits[0].getInPoint(1))!==0||frame(hits[0].getOutPoint(1))!==row[3]-row[1])throw Error('素材时长有误 '+row[5]);replacement.push(hits[0]);}
 var touched=-1;
 try{for(i=0;i<edits.length;i++){row=edits[i];touched=i;s.videoTracks[row[0]].overwriteClip(replacement[i],String(row[1]*T));cs=range(row[0],row[1],row[3]);if(cs.length!==1||!exact(cs[0],row[1],row[3],row[5]))throw Error('剪点核对失败 '+row[5]);}
   s.setPlayerPosition(cursor);save();}
 catch(e){for(i=touched;i>=0;i--){row=edits[i];cs=range(row[0],row[1],row[3]);for(var j=cs.length-1;j>=0;j--)if(cs[j].projectItem.nodeId===replacement[i].nodeId)cs[j].remove(false,false);s.videoTracks[row[0]].overwriteClip(original[i],String(row[1]*T));}s.setPlayerPosition(cursor);save();throw e;}
 return JSON.stringify({full:full,clear:full+plan.clear,end:end,remaining:end-full-plan.clear});
})()
