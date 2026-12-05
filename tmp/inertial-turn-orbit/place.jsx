(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0];
 var begin=28202,tail=28319,end=29723,src=File("D:/传送门/剪辑/视频/第三节_门的惯性运动_标题慢读.mp4"),f=File("D:/传送门/剪辑/视频/第三节_平滑回望与静态环绕A门.mp4");
 if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000||!f.exists)throw Error("序列或素材不符");
 function scan(){var inside=[],other=[];
 for(var k=0;k<s.videoTracks.numTracks;k++){var clips=s.videoTracks[k].clips;
 for(var i=0;i<clips.numItems;i++){var c=clips[i],a=c.start.ticks/T,b=c.end.ticks/T;
 if(a<end&&b>begin)inside.push([k,c]);else if(!(k===0&&a===28069))other.push([k,c.nodeId,a,b,c.inPoint.ticks,c.outPoint.ticks].join('/'));}}
 return {inside:inside,other:other.join('|')};}
 var prior=scan(),z=prior.inside;if(z.length!==1||z[0][0]!==0)throw Error("目标范围已有其他画面");var c=z[0][1];
 if(c.projectItem.getMediaPath()!==src.fsName||c.start.ticks/T!==28069||c.end.ticks/T!==tail||c.inPoint.ticks/T!==61||c.outPoint.ticks/T!==311||c.getSpeed()!==1)throw Error("当前标题镜头已更改");
 var found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);if(!found||!found.length){p.importFiles([f.fsName],true,p.rootItem,false);found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
 if(!found||!found.length)throw Error("导入失败");v.overwriteClip(found[0],String(T*begin));
 var after=scan(),rows=after.inside;if(after.other!==prior.other||rows.length!==1)throw Error("其他视频位置变化");
 c=rows[0][1];if(rows[0][0]!==0||c.start.ticks/T!==begin||c.end.ticks/T!==end||c.inPoint.ticks/T!==0||c.outPoint.ticks/T!==end-begin||c.projectItem.getMediaPath()!==f.fsName)throw Error("新片段边界或素材不符");
 var left=null;for(var i=0;i<v.clips.numItems;i++)if(v.clips[i].start.ticks/T===28069)left=v.clips[i];
 if(!left||left.projectItem.getMediaPath()!==src.fsName||left.end.ticks/T!==begin||left.outPoint.ticks/T!==194||left.inPoint.ticks/T!==61)throw Error("前镜衔接异常");
 var ok=p.save();if(ok!==true&&ok!==0)throw Error("保存失败");return [begin,end,end-begin].join(" / ");
})();
