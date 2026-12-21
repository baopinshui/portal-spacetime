(function(){
  var p=app.project,s=p.activeSequence,T=4233600000,start=94255,show=94706,end=96269;
  var root='D:/传送门/',project=File(root+'剪辑/传送门.prproj'),backup=File(root+'tmp/chapter-six-conservation/before.prproj');
  var rows=[
    [0,start,show,'第六节_推近A门与厚度复原.mp4'],[0,show,end,'第六节_两条守恒律下的A门环绕.mp4'],
    [1,start,start+34,'第六节_叠照与红叉退场.png'],[1,show,end,'第六节_切向动量与有效势守恒.png']
  ];
  function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
  function tm(t){var x=new Time();x.ticks=String(t);return x;}
  function at(track,frame){var tr=s.videoTracks[track];for(var j=0;j<tr.clips.numItems;j++)if(tr.clips[j].start.ticks/T===frame)return tr.clips[j];return null;}
  function fx(c,n){for(var j=0;j<c.components.numItems;j++)if(c.components[j].matchName===n)return c.components[j];throw Error(n);}
  function val(c,prop,k){return prop.getValueAtTime(tm(Number(c.inPoint.ticks)+k*T));}
  function key(c,prop,k,value){
    if(!prop.isTimeVarying())prop.setTimeVarying(true);
    var t=tm(Number(c.inPoint.ticks)+k*T);prop.addKey(t);prop.setValueAtKey(t,value,false);
  }
  function saveItem(file){var a=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
    if(!a.length){p.importFiles([file.fsName],true,p.rootItem,false);a=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
    if(a.length!==1)throw Error('素材 '+file.name);return a[0];}
  if(!s||s.name!=='传送门'||p.path!==project.fsName||Number(s.timebase)!==T)throw Error('工程不符');
  var previous=at(0,92961),tip=at(4,93938),reference=at(1,73048);
  if(!previous||previous.end.ticks/T!==start||previous.projectItem.getMediaPath()!==File(root+'剪辑/视频/第六节_右屏展开与静态环绕A门.mp4').fsName||
     !tip||tip.end.ticks/T!==start||!reference||reference.name!=='第五节_非惯性门完整度规.png')throw Error('前镜或公式参考已变化');
  for(var i=0;i<s.videoTracks.numTracks;i++){var tr=s.videoTracks[i];for(var j=0;j<tr.clips.numItems;j++){
    var old=tr.clips[j];if(old.start.ticks/T<end&&old.end.ticks/T>start)throw Error('区间已有画面');}}
  var oldBlur=fx(previous,'AE.ADBE Gaussian Blur 2'),amount=val(previous,oldBlur.properties[0],1293);
  var style=fx(reference,'AE.ADBE Opacity').properties[0],rkeys=style.getKeys();
  if(Math.abs(amount-42)>.1||rkeys.length<4||backup.exists)throw Error('参考状态或备份有变');
  var position=s.getPlayerPosition().ticks,files=[],items=[],placed=[];
  for(i=0;i<rows.length;i++){var f=File(root+'剪辑/视频/'+rows[i][3]);if(!f.exists)throw Error('无文件 '+f.name);files.push(f);}
  save();if(!project.copy(backup.fsName))throw Error('备份失败');
  for(i=0;i<rows.length;i++){
    var it=saveItem(files[i]),duration=rows[i][2]-rows[i][1],offset=Number(it.getInPoint(1).ticks);
    if(i>=2)it.setOutPoint(tm(offset+duration*T).seconds,1);
    if(Math.abs((Number(it.getOutPoint(1).ticks)-offset)/T-duration)>(i>=2?1:.001))throw Error('帧数不符 '+i);
    items.push(it);
  }
  try{
    for(i=0;i<rows.length;i++){var e=rows[i];s.videoTracks[e[0]].overwriteClip(items[i],String(e[1]*T));
      var c=at(e[0],e[1]);if(!c||c.projectItem.nodeId!==items[i].nodeId)throw Error('插入失败 '+i);
      placed.push(c);if(c.end.ticks/T!==e[2])c.end=tm(e[2]*T);
      if(c.end.ticks/T!==e[2])throw Error('剪辑点 '+i);
    }
    app.enableQE();var qt=qe.project.getActiveSequence().getVideoTrackAt(0),qc=null;
    for(j=0;j<qt.numItems;j++){c=qt.getItemAt(j);if(c&&c.start&&c.start.ticks/T===start&&c.end.ticks/T===show)qc=c;}
    var effect=qe.project.getVideoEffectByName(oldBlur.displayName);if(!qc||!effect)throw Error('无高斯模糊');
    qc.addVideoEffect(effect);var props=fx(placed[0],'AE.ADBE Gaussian Blur 2').properties;
    props[1].setValue(oldBlur.properties[1].getValue(),false);props[2].setValue(oldBlur.properties[2].getValue(),false);
    function fade(c,f,n,v){
      for(var k=0;k<=n;k+=2){var u=k/n;key(c,f,k,v*(1-u*u*u*(10+u*(-15+6*u))));}
    }
    fade(placed[0],props[0],38,amount);fade(placed[2],fx(placed[2],'AE.ADBE Opacity').properties[0],32,100);
    var opacity=fx(placed[3],'AE.ADBE Opacity').properties[0];
    var referenceFrames=(Number(reference.end.ticks)-Number(reference.start.ticks))/T;
    for(j=0;j<rkeys.length;j++){var local=(Number(rkeys[j].ticks)-Number(reference.inPoint.ticks))/T;
      var target=local<referenceFrames/2?local:end-show-referenceFrames+local;
      key(placed[3],opacity,target,style.getValueAtTime(rkeys[j]));
    }
    if(Math.abs(val(placed[0],props[0],39))>.01||Math.abs(val(placed[3],opacity,32)-100)>.05)throw Error('淡变核对失败');
    s.setPlayerPosition(position);save();
  }catch(err){for(i=placed.length-1;i>=0;i--)placed[i].remove(false,false);s.setPlayerPosition(position);save();throw err;}
  return 'Installed '+start+' '+show+' '+end;
})();
