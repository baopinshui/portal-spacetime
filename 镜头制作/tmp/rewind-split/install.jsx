(function(){
    var p=app.project,s=p.activeSequence,T=Number(s.timebase),base='D:/传送门/剪辑/视频/';
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||T!==4233600000)throw Error('序列不符');
    var start=35751,edits=[[0,36480,'第三节_出门右上前方回望B.mp4','第三节_回溯与双门同步分屏.mp4']];
    for(var i=0;i<edits.length;i++){
      var e=edits[i],tr=s.videoTracks[e[0]],join=false;
      for(var j=0;j<tr.clips.numItems;j++){
        var c=tr.clips[j];
        if(c.start.ticks/T<e[1]&&c.end.ticks/T>start)throw Error('目标区间已占用');
        if(c.end.ticks/T===start&&c.projectItem.getMediaPath()===File(base+e[2]).fsName)join=true;
      }
      if(!join)throw Error('前一片段已变更');
      var file=File(base+e[3]);if(!file.exists)throw Error('素材缺失');
      var items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
      if(!items.length){p.importFiles([file.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
      if(!items.length)throw Error('导入失败');e.push(items[0]);
    }
    var replaceFile=File(base+'第三节_出门右上前方柔停回望B.mp4'), oldFile=File(base+'第三节_出门右上前方回望B.mp4');
    if(!replaceFile.exists)throw Error('双门前段缺失');
    var prior=null,tr=s.videoTracks[0];
    for(var i=0;i<tr.clips.numItems;i++){
      var c=tr.clips[i];if(c.start.ticks/T===34878&&c.end.ticks/T===35751&&c.projectItem.getMediaPath()===oldFile.fsName)prior=c.projectItem;
    }
    if(!prior||!prior.canChangeMediaPath())throw Error('前段素材不符');
    var priorName=prior.name,placed=[];
    try{
      for(var i=0;i<edits.length;i++){
        var e=edits[i],tr=s.videoTracks[e[0]];
        tr.overwriteClip(e[4],String(start*T));var clip=null;
        for(var j=0;j<tr.clips.numItems;j++)if(tr.clips[j].start.ticks/T===start)clip=tr.clips[j];
        if(!clip)throw Error('插入失败');placed.push(clip);
        if(clip.end.ticks/T!==e[1]||clip.inPoint.ticks/T!==0||clip.projectItem.nodeId!==e[4].nodeId)throw Error('帧边界不符');
      }
      prior.changeMediaPath(replaceFile.fsName,true);
      if(prior.getMediaPath()!==replaceFile.fsName)throw Error('前段重新链接失败');
      prior.name='第三节_出门右上前方柔停回望B';
      return p.save();
    }catch(error){if(prior.getMediaPath()===replaceFile.fsName){prior.changeMediaPath(oldFile.fsName,true);prior.name=priorName;}for(var i=placed.length-1;i>=0;i--)placed[i].remove(false,false);throw error;}
})();
