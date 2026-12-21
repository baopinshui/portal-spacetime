(function(){
  var p=app.project,s=p.activeSequence,T=4233600000,a=89195,b=90098,base='D:/传送门/';
  var project=File(base+'剪辑/传送门.prproj'),backup=File(base+'tmp/chapter-six-clock-holonomy-tip/before-gradient.prproj');
  var oldFile=File(base+'剪辑/视频/第六节_门面和乐与参考时钟提示.png'),fresh=File(base+'剪辑/视频/第六节_参考时钟提示上方渐变暗底.png');
  function tm(ticks){var t=new Time();t.ticks=String(ticks);return t;}
  function save(){var v=p.save();if(v!==0&&v!==true)throw Error('保存失败');}
  if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==project.fsName||backup.exists||!fresh.exists)throw Error('工程或备份状态有变');
  function find(tr,item){for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];if(c.start.ticks/T===a&&c.projectItem.nodeId===item.nodeId)return c;}return null;}
  function op(c){for(var i=0;i<c.components.numItems;i++){var fx=c.components[i];if(fx.matchName==='AE.ADBE Opacity')return fx.properties[0];}throw Error('无不透明度');}
  var lower=s.videoTracks[1],upper=s.videoTracks[2],text=null;
  for(var i=0;i<lower.clips.numItems;i++){var c=lower.clips[i];if(c.start.ticks/T===a&&c.end.ticks/T===b&&c.projectItem.getMediaPath()===oldFile.fsName)text=c;}
  if(!text)throw Error('未找到原提示');
  for(i=0;i<upper.clips.numItems;i++){c=upper.clips[i];if(c.start.ticks/T<b&&c.end.ticks/T>a)throw Error('上轨已有画面');}
  var it=text.projectItem,oldName=text.name,pos=s.getPlayerPosition().ticks;
  var original=op(text),ks=original.getKeys(),keys=[];
  if(!ks||ks.length!==10||text.components.numItems!==2)throw Error('原提示效果已变化');
  for(i=0;i<ks.length;i++)keys.push([Number(ks[i].ticks)-Number(text.inPoint.ticks),original.getValueAtTime(ks[i])]);
  save();if(!project.copy(backup.fsName))throw Error('备份失败');
  var matches=p.rootItem.findItemsMatchingMediaPath(fresh.fsName,1);
  if(!matches.length){p.importFiles([fresh.fsName],true,p.rootItem,false);matches=p.rootItem.findItemsMatchingMediaPath(fresh.fsName,1);}
  if(matches.length!==1)throw Error('暗底导入失败');
  var gr=matches[0];gr.setOutPoint(tm(Number(gr.getInPoint(1).ticks)+(b-a)*T).seconds,1);
  function place(track,item,name){
    var span=(Number(item.getOutPoint(1).ticks)-Number(item.getInPoint(1).ticks))/T;
    if(Math.abs(span-(b-a))>1)throw Error('素材出入点有变 '+name);
    for(var z=0;z<track.clips.numItems;z++){var occupied=track.clips[z];if(occupied.start.ticks/T<a+Math.max(span+1,b-a)&&occupied.end.ticks/T>a)throw Error('目标轨道已占用');}
    track.overwriteClip(item,String(a*T));var added=find(track,item);
    if(!added)throw Error('插入失败 '+name);
    try{
      if(added.end.ticks/T!==b)added.end=tm(b*T);
      if(added.end.ticks/T!==b)throw Error('剪辑点有误');
      var fade=op(added);fade.setTimeVarying(true);
      for(var m=0;m<keys.length;m++){var t=tm(Number(added.inPoint.ticks)+keys[m][0]);fade.addKey(t);fade.setValueAtKey(t,keys[m][1],false);}
      if(added.name!==name)added.name=name;
      return added;
    }catch(e){added.remove(false,false);throw e;}
  }
  var top=null,bottom=null,removed=false;
  try{
    top=place(upper,it,oldName);
    text.remove(false,false);removed=true;
    bottom=place(lower,gr,'第六节_参考时钟提示上方渐变暗底.png');
    s.setPlayerPosition(pos);save();
  }catch(e){
    if(bottom)bottom.remove(false,false);if(removed)place(lower,it,oldName);if(top)top.remove(false,false);
    s.setPlayerPosition(pos);save();throw e;
  }
  return 'Saved dedicated gradient V2 and tip V3 '+a+'–'+b;
})();
