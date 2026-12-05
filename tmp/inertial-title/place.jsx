(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),a=27948,b=28259;
 if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("工程或时间基准变化");
 var media=File("D:/传送门/剪辑/视频/第三节_门的惯性运动.mp4");if(!media.exists)throw Error("素材缺失");
 function outside(){
  var rows=[],cut=false,inside=[];
  for(var k=0;k<s.videoTracks.numTracks;k++){
   var cs=s.videoTracks[k].clips;
   for(var j=0;j<cs.numItems;j++){
    var c=cs[j],x=Number(c.start.ticks)/T,y=Number(c.end.ticks)/T;
    if(k===0&&y===a&&c.name.indexOf("临界像")!==-1)cut=true;
    if(y>a&&x<b)inside.push([k,x,y,c.projectItem.getMediaPath(),Number(c.inPoint.ticks)/T,Number(c.outPoint.ticks)/T]);
    else rows.push([k,c.nodeId,x,y,c.inPoint.ticks,c.outPoint.ticks].join("/"));
   }
  }
  if(!cut)throw Error("前镜剪点变化");return {other:rows.join("|"),inside:inside};
 }
 var before=outside();if(before.inside.length)throw Error("章节位置已有画面");
 var matches=p.rootItem.findItemsMatchingMediaPath(media.fsName,1);
 if(!matches||!matches.length){p.importFiles([media.fsName],true,p.rootItem,false);matches=p.rootItem.findItemsMatchingMediaPath(media.fsName,1);}
 if(!matches||!matches.length)throw Error("导入失败");
 s.videoTracks[0].overwriteClip(matches[0],String(T*a));
 var after=outside(),clips=after.inside,expected=[0,a,b,media.fsName,0,b-a].join("|");
 if(before.other!==after.other||clips.length!==1||clips[0].join("|")!==expected)throw Error("核对边界失败 "+clips);
 var saved=p.save();if(saved!==0&&saved!==true)throw Error("保存失败");
 return expected;
})();
