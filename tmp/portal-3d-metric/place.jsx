(function(){
var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[1],base="D:/传送门/剪辑/视频/";
if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("工程或时间基准发生变化");
function time(n){var t=new Time();t.ticks=String(n*T);return t;}
var edits=[
 {baseStart:19506,baseEnd:20009,match:"第二节_双门与R_a_h滑条.mp4",start:19506+84,end:20009,name:"注释_三维门面与门框度规.png"},
 {baseStart:26294,baseEnd:26836,match:"第二节_薄门面与固有长度_翻纸环绕.mp4",start:26558,end:26294+487,name:"注释_紫黑斜线与束缚测地线.png"}
];
var installed=[],report=[];
for(var i=0;i<edits.length;i++){
 var e=edits[i],ok=false;
 for(var j=0;j<s.videoTracks[0].clips.numItems;j++){var c=s.videoTracks[0].clips[j];if(c.start.ticks/T===e.baseStart&&c.end.ticks/T===e.baseEnd&&c.projectItem.getMediaPath().indexOf(e.match)>=0)ok=true;}
 if(!ok)throw Error("底图与时段不符 "+e.match);
 for(var k=0;k<v.clips.numItems;k++){var c=v.clips[k];if(Number(c.start.ticks)/T<e.end+2 && Number(c.end.ticks)/T>e.start)throw Error("V2区间已占用");}
 var f=File(base+e.name);if(!f.exists)throw Error("缺素材 "+f.fsName);
 var found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);if(!found||!found.length){if(!p.importFiles([f.fsName],true,p.rootItem,false))throw Error("导入失败");found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
 e.it=found[0];var initial=Number(e.it.getInPoint(1).ticks)/T;e.it.setOutPoint(time(initial+e.end-e.start).seconds,1);
 var length=(Number(e.it.getOutPoint(1).ticks)-Number(e.it.getInPoint(1).ticks))/T;if(Math.abs(length-(e.end-e.start))>3)throw Error("素材出点异常 "+e.name+" "+initial+" "+length+" want "+(e.end-e.start));
}
try{
 for(var i=0;i<edits.length;i++){
  var e=edits[i];v.overwriteClip(e.it,time(e.start).ticks);
  var clip=null;for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.start.ticks/T===e.start&&c.projectItem.nodeId===e.it.nodeId)clip=c;}
  if(!clip)throw Error("未插入 "+e.name);installed.push(clip);
  if(clip.end.ticks/T!==e.end)clip.end=time(e.end);
  if(clip.end.ticks/T!==e.end)throw Error("时长异常");
  var opacity=null;for(var k=0;k<clip.components.numItems;k++){var eff=clip.components[k];if(eff.matchName==="AE.ADBE Opacity"||eff.displayName==="不透明度"||eff.displayName==="Opacity")opacity=eff.properties[0];}
  if(!opacity)throw Error("无不透明度属性");opacity.setTimeVarying(true);
  var off=Number(clip.inPoint.ticks)/T,last=e.end-e.start-1,keys=[[0,0],[6,18],[14,82],[20,100],[last-16,100],[last-8,50],[last,0]];
  for(var j=0;j<keys.length;j++){var t=time(off+keys[j][0]);opacity.addKey(t);opacity.setValueAtKey(t,keys[j][1],false);}
  report.push([e.name,clip.start.ticks/T,clip.end.ticks/T].join(" "));
 }
 var saved=p.save();if(saved!==true&&saved!==0)throw Error("保存失败");return report.join("\n");
}catch(err){for(var i=installed.length-1;i>=0;i--)installed[i].remove(false,false);throw err;}
})();


