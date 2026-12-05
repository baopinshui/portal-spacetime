(function(){
var p=app.project,s=p.activeSequence,T=Number(s.timebase),cut=34600,N=18,base='D:/传送门/剪辑/视频/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||T!==4233600000)throw Error('工程或序列不符');
var source=File(base+'第三节_B门停驻_交叉叠化.mp4'),tr=s.videoTracks[1],v=s.videoTracks[0],match=0;
for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.end.ticks/T===cut&&c.projectItem.getMediaPath()===File(base+'第三节_双门法向boost_低速快时.mp4').fsName)match++;if(c.start.ticks/T===cut&&c.projectItem.getMediaPath()===File(base+'第三节_B门停驻与A门前行.mp4').fsName)match++;}
if(match!==2||!source.exists)throw Error('切点素材不符');
for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];if(c.start.ticks/T<cut+N&&c.end.ticks/T>cut)throw Error('目标轨有素材');}
var items=p.rootItem.findItemsMatchingMediaPath(source.fsName,1);if(!items.length){p.importFiles([source.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(source.fsName,1);}
tr.overwriteClip(items[0],String(cut*T));
var clip=null;for(var j=0;j<tr.clips.numItems;j++)if(tr.clips[j].start.ticks/T===cut)clip=tr.clips[j];
if(!clip)throw Error('未插入');
try{
 if(clip.end.ticks/T!==cut+N)throw Error('时长错误');
 var opacity=null;for(var j=0;j<clip.components.numItems;j++)if(clip.components[j].matchName==='AE.ADBE Opacity')opacity=clip.components[j].properties[0];
 if(!opacity)throw Error('未找到不透明度');
 function time(k){var t=new Time();t.ticks=String(k*T);return t;}
 opacity.setTimeVarying(true);
 var a=time(0),b=time(N-1);opacity.addKey(a);opacity.addKey(b);opacity.setValueAtKey(a,100,false);opacity.setValueAtKey(b,0,true);
 if(Math.abs(opacity.getValueAtTime(time(8))-53)>5)throw Error('叠化不透明度异常 '+opacity.getValueAtTime(time(8)));
 return p.save();
}catch(e){clip.remove(false,false);throw e;}
})()
