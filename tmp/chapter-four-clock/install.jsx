(function(){
    var p=app.project,s=p.activeSequence,T=Number(s.timebase),base='D:/传送门/剪辑/视频/';
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||T!==4233600000)throw Error('序列不符');
    var start=38329,finish=39413,track=s.videoTracks[0],join=false;
    for(var j=0;j<track.clips.numItems;j++){
      var c=track.clips[j];
      if(c.start.ticks/T<finish&&c.end.ticks/T>start)throw Error('目标区间已占用');
      if(c.end.ticks/T===start&&c.projectItem.getMediaPath()===File(base+'第三节_静能动量解释错号.mp4').fsName)join=true;
    }
    if(!join)throw Error('前一段分屏已变更');
    var edits=[[0,39413,'第四节_方块钟时停与洛伦兹和乐.mp4',38329]];
    for(var i=0;i<edits.length;i++){
      var e=edits[i],file=File(base+e[2]);if(!file.exists)throw Error('素材缺失 '+e[2]);
      var items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
      if(!items.length){p.importFiles([file.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
      if(!items.length)throw Error('导入失败');e.push(items[0]);
    }
    var placed=[];
    try{
      for(var i=0;i<edits.length;i++){
        var e=edits[i],tr=s.videoTracks[e[0]];
        tr.overwriteClip(e[4],String(e[3]*T));var clip=null;
        for(var j=0;j<tr.clips.numItems;j++)if(tr.clips[j].start.ticks/T===e[3])clip=tr.clips[j];
        if(!clip)throw Error('插入失败');placed.push(clip);
        if(clip.end.ticks/T!==e[1]||clip.inPoint.ticks/T!==0||clip.projectItem.nodeId!==e[4].nodeId)throw Error('帧边界不符');
      }
      return p.save();
    }catch(error){for(var i=placed.length-1;i>=0;i--)placed[i].remove(false,false);throw error;}
})();
