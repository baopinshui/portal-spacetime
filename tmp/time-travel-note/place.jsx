(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),start=48004,end=48153;
 function tm(n){var t=new Time();t.ticks=String(Math.round(n*T));return t;}
 var f=File("D:/传送门/剪辑/视频/注释_时间旅行.png"),v=s.videoTracks[1];
 if(s.name!="传送门"||p.path!=File("D:/传送门/剪辑/传送门.prproj").fsName||T!=4233600000||!f.exists)throw Error("工程或素材不匹配");
 var found=false;for(var i=0;i<s.videoTracks[0].clips.numItems;i++){
  var q=s.videoTracks[0].clips[i];if(q.start.ticks/T==47094&&q.end.ticks/T==48153&&q.projectItem.getMediaPath().indexOf("第四节_重提原题_固定镜头快退.mp4")>=0)found=true;
 }if(!found)throw Error("底图时间变化");
 var items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
 if(!items||!items.length){if(!p.importFiles([f.fsName],true,p.rootItem,false))throw Error("导入失败");items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
 var it=items[0],initial=it.getInPoint(1).ticks/T;
 it.setOutPoint(tm(initial+end-start).seconds,1);
 var length=(it.getOutPoint(1).ticks-it.getInPoint(1).ticks)/T;
 if(length<1||Math.abs(length-(end-start))>2)throw Error("素材出点 "+length+" / "+initial);
 for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.start.ticks/T<end+2 && c.end.ticks/T>start)throw Error("V2已有素材");}
 v.overwriteClip(it,tm(start).ticks);var note=null;
 for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.start.ticks/T==start&&c.projectItem.nodeId==it.nodeId)note=c;}
 if(!note)throw Error("未找到叠加层");
 try{
  if(note.end.ticks/T!=end)note.end=tm(end);
  var effect=null;for(var j=0;j<note.components.numItems;j++){var eff=note.components[j];if(eff.matchName=="AE.ADBE Opacity"||eff.displayName=="不透明度"||eff.displayName=="Opacity"){effect=eff;break;}}
  if(!effect)throw Error("未找到不透明度");
  var prop=effect.properties[0], offset=Number(note.inPoint.ticks)/T;
  prop.setTimeVarying(true);
  var keys=[[0,0],[4,15],[11,85],[15,100],[136,100],[143,65],[148,0]];
  for(var k=0;k<keys.length;k++){var t=tm(offset+keys[k][0]);prop.addKey(t);prop.setValueAtKey(t,keys[k][1],false);}
  if(note.end.ticks/T!=end)throw Error("时长异常");
  var res=p.save();if(res!==true&&res!==0)throw Error("工程保存失败");
  return [note.name,note.start.ticks/T,note.end.ticks/T,offset,prop.displayName].join(" | ");
 }catch(e){note.remove(false,false);throw e;}
})();
