(function(){
    var p=app.project,s=p.activeSequence,T=Number(s.timebase),base='D:/传送门/剪辑/视频/';
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||T!==4233600000)throw Error('序列不符');
    var edits=[
      [30884,31427,'第三节_总静能薄门极限.mov','第三节_总静能薄门极限_亮时加底.mov'],
      [31427,33022,'第三节_薄门静能代入数值.mov','第三节_薄门静能代入数值_连续底.mov']
    ];
    for(var k=0;k<edits.length;k++){
      var e=edits[k],found=null;
      for(var i=0;i<s.videoTracks[1].clips.numItems;i++){
        var c=s.videoTracks[1].clips[i];
        if(c.start.ticks/T===e[0]&&c.end.ticks/T===e[1])found=c;
      }
      if(!found||found.projectItem.getMediaPath()!==File(base+e[2]).fsName)throw Error('原公式片段已变更');
      if(!File(base+e[3]).exists||!found.projectItem.canChangeMediaPath())throw Error('素材不可替换');
      e.push(found);
    }
    for(var k=0;k<edits.length;k++){
      var e=edits[k],c=e[4],f=File(base+e[3]);
      c.projectItem.changeMediaPath(f.fsName,true);
      c.projectItem.name=e[3].replace('.mov','');
      if(c.projectItem.getMediaPath()!==f.fsName||c.start.ticks/T!==e[0]||c.end.ticks/T!==e[1])throw Error('重新链接失败');
    }
    return p.save();
})();
