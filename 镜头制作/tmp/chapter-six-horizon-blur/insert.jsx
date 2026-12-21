(function(){
 var T=4233600000,start=105145,end=106028,root='D:/传送门/',p=app.project,s=p.activeSequence;
 var dest=File(root+'剪辑/传送门.prproj'),backup=File(root+'tmp/chapter-six-horizon-blur/before.prproj');
 var table=[[0,start,end,"第六节_虚化过渡至静止B门前.mp4"],[1,105316,105685,"第六节_Bi与Cao原文_翻阅至视界阴影图14.mp4"]];
 function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
 function at(tr,t){var clips=s.videoTracks[tr].clips;for(var j=0;j<clips.numItems;j++)if(clips[j].start.ticks/T===t)return clips[j];return null;}
 if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==dest.fsName||backup.exists)throw Error('工程或备份状态有变');
 var prev=at(0,104443);if(!prev||prev.end.ticks/T!==start||prev.projectItem.getMediaPath()!==File(root+'剪辑/视频/第六节_自由飞入B门左侧视界并从A门出射.mp4').fsName)throw Error('上一镜有变');
 for(var v=0;v<s.videoTracks.numTracks;v++){var tr=s.videoTracks[v];for(var i=0;i<tr.clips.numItems;i++){
  var c=tr.clips[i];if(c.start.ticks/T<end&&c.end.ticks/T>start)throw Error('目标区间已有画面 '+c.name);
 }}
 function fx(clip,name){for(var j=0;j<clip.components.numItems;j++){var f=clip.components[j];if(f.matchName===name)return f;}throw Error('Effect '+name);}
 function time(ticks){var t=new Time();t.ticks=String(ticks);return t;}
 function key(c,p,k,v){var t=time(Number(c.inPoint.ticks)+(start+k-c.start.ticks/T)*T);
   if(!p.isTimeVarying())p.setTimeVarying(true);p.addKey(t);p.setValueAtKey(t,v,false);}
 function blend(x){return x*x*x*(10+x*(-15+6*x));}
 function curve(c,p,keys){
   var j,k;
   for(j=0;j<keys.length;j++){var r=keys[j];key(c,p,r[0],r[1]);if(j===keys.length-1)break;
     var n=keys[j+1];if(String(n[1])===String(r[1]))continue;
     for(k=r[0]+5;k<n[0];k+=5){var u=blend((k-r[0])/(n[0]-r[0]));
        var v=r[1] instanceof Array?[r[1][0]+(n[1][0]-r[1][0])*u,r[1][1]+(n[1][1]-r[1][1])*u]:r[1]+(n[1]-r[1])*u;
        key(c,p,k,v);
     }
   }
 }
 function soften(c,idx,ks){
    var qt=qe.project.getActiveSequence().getVideoTrackAt(table[idx][0]),qb=null;
    for(var j=0;j<qt.numItems;j++){var q=qt.getItemAt(j);if(q&&q.start&&q.start.ticks===c.start.ticks&&q.end.ticks===c.end.ticks)qb=q;}
    if(!qb)throw Error('找不到要虚化的片段 '+c.name);
    qb.addVideoEffect(blurEffect);
    var f=fx(c,'AE.ADBE Gaussian Blur 2').properties;
    f[1].setValue(refProps[1].getValue(),false);f[2].setValue(refProps[2].getValue(),false);
    curve(c,f[0],ks);
 }

 var example=null;
 for(var ii=0;ii<s.videoTracks[0].clips.numItems;ii++){
    var candidate=s.videoTracks[0].clips[ii];
    if(candidate.name.indexOf('右屏展开与静态环绕A门')>=0)example=candidate;
 }
 if(!example)throw Error('缺少虚化参考或前景轨道');
 var ref=fx(example,'AE.ADBE Gaussian Blur 2'),refProps=ref.properties;
 app.enableQE();var blurEffect=qe.project.getVideoEffectByName(ref.displayName);
 if(!blurEffect)throw Error('无法加载参考片段的高斯模糊');
 var items=[],placed=[],pos=s.getPlayerPosition().ticks;
 for(i=0;i<table.length;i++)if(!File(root+'剪辑/视频/'+table[i][3]).exists)throw Error('缺少素材 '+table[i][3]);
 save();if(!dest.copy(backup.fsName))throw Error('备份失败');
 for(i=0;i<table.length;i++){
  var row=table[i],f=File(root+'剪辑/视频/'+row[3]),m=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
  if(!m.length){p.importFiles([f.fsName],true,p.rootItem,false);m=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
  if(m.length!==1||Number(m[0].getInPoint(1).ticks)!==0||Number(m[0].getOutPoint(1).ticks)/T!==row[2]-row[1])throw Error('源时长 '+row[3]);
  items.push(m[0]);
 }
 try{
  for(i=0;i<table.length;i++){row=table[i];s.videoTracks[row[0]].overwriteClip(items[i],String(row[1]*T));
   c=at(row[0],row[1]);if(!c||c.projectItem.nodeId!==items[i].nodeId)throw Error('插入失败 '+row[3]);
   placed.push(c);if(c.end.ticks/T!==row[2])throw Error('末帧 '+row[3]);
  }
  soften(placed[0],0,[[0,0],[171,0],[213,42],[498,42],[540,0],[882,0]]);
  var overlay=placed[1],motion=fx(overlay,'AE.ADBE Motion').properties,opacity=fx(overlay,'AE.ADBE Opacity').properties[0];
  motion[1].setValue(100,false);var center=motion[0].getValue();
  if(Math.abs(center[0]-.5)>.00001||Math.abs(center[1]-.5)>.00001)throw Error('论文小窗中心偏移');
  var alpha=[[0,0],[6,7],[26,93],[32,100],[334,100],[340,94],[362,6],[368,0]];
  for(var j=0;j<alpha.length;j++)key(overlay,opacity,171+alpha[j][0],alpha[j][1]);
  var blur=fx(placed[0],"AE.ADBE Gaussian Blur 2").properties[0];
  if(blur.getValueAtTime(time(540*T))!==0||Math.abs(blur.getValueAtTime(time(320*T))-42)>.01)throw Error("虚化关键帧不符");
  s.setPlayerPosition(pos);save();
 }catch(err){for(i=placed.length-1;i>=0;i--)placed[i].remove(false,false);s.setPlayerPosition(pos);save();throw err;}
 return 'Installed '+start+' '+end;
})();
