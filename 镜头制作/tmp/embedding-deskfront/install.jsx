(function(){
    var p=app.project,s=p.activeSequence,T=Number(s.timebase),base='D:/传送门/剪辑/视频/';
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('序列不符');
    var file=File(base+'第三节_门参数复原与桌面嵌入回归_桌前左折.mp4');
    if(!file.exists)throw Error('素材缺失');
    var list=s.videoTracks[0].clips;
    for(var i=0;i<list.numItems;i++){
      var c=list[i];if(c.start.ticks/T!==33022||c.end.ticks/T!==33539)continue;
      var item=c.projectItem;
      if(item.getMediaPath()!==File(base+'第三节_门参数复原与桌面嵌入回归_正面.mp4').fsName)throw Error('当前素材已变更');
      if(!item.canChangeMediaPath())throw Error('无法重新链接');
      item.changeMediaPath(file.fsName,true);item.name='第三节_门参数复原与桌面嵌入回归_桌前左折';
      if(item.getMediaPath()!==file.fsName||c.end.ticks/T!==33539)throw Error('重新链接失败');
      return p.save();
    }
    throw Error('未找到原片段');
})();
