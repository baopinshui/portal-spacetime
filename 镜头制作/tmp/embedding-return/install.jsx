(function(){
    var p=app.project,s=p.activeSequence,T=Number(s.timebase),base='D:/传送门/剪辑/视频/';
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||T!==4233600000)throw Error('序列不符');
    var start=33022,edits=[
      [0,33539,'第三节_薄门环绕与静能量级.mp4','第三节_门参数复原与桌面嵌入回归.mp4'],
      [1,33053,'第三节_薄门静能代入数值_连续底.mov','第三节_静能公式退场.mov']
    ];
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
    var placed=[];
    try{
      for(var i=0;i<edits.length;i++){
        var e=edits[i],tr=s.videoTracks[e[0]];
        tr.overwriteClip(e[4],String(start*T));var clip=null;
        for(var j=0;j<tr.clips.numItems;j++)if(tr.clips[j].start.ticks/T===start)clip=tr.clips[j];
        if(!clip)throw Error('插入失败');placed.push(clip);
        if(clip.end.ticks/T!==e[1]||clip.inPoint.ticks/T!==0||clip.projectItem.nodeId!==e[4].nodeId)throw Error('帧边界不符');
      }
      return p.save();
    }catch(error){for(var i=placed.length-1;i>=0;i--)placed[i].remove(false,false);throw error;}
})();
