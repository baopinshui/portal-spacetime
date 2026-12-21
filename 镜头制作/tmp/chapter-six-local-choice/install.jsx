(function(){
 var T=4233600000,start=99946,end=103236,root='D:/传送门/',p=app.project,s=p.activeSequence;
 var dest=File(root+'剪辑/传送门.prproj'),backup=File(root+'tmp/chapter-six-local-choice/before.prproj');
 var table=[[0, 99946, 103236, "第六节_双门复合运动接竖轴翻转.mp4"], [1, 99946, 102684, "第六节_和乐回顾地面仰看B门.mp4"], [2, 100554, 102684, "第六节_和乐回顾三只圆盘钟.mp4"], [3, 100381, 102684, "第六节_两种和乐的勾叉与问号.mov"], [4, 101018, 101678, "第六节_门面与过门回路的快度和乐.mov"], [4, 101678, 102047, "第六节_动态嵌入与全局时间.mov"]];
 function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
 function at(tr,t){var clips=s.videoTracks[tr].clips;for(var j=0;j<clips.numItems;j++)if(clips[j].start.ticks/T===t)return clips[j];return null;}
 if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==dest.fsName||backup.exists)throw Error('工程或备份状态有变');
 var prev=at(0,99299);if(!prev||prev.end.ticks/T!==start||prev.projectItem.getMediaPath()!==File(root+'剪辑/视频/第六节_复合运动的有限厚度门.mp4').fsName)throw Error('上一镜有变');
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
 function alpha(c,ks){curve(c,fx(c,'AE.ADBE Opacity').properties[0],ks);}
 function place(c,a,b,x){
    var m=fx(c,'AE.ADBE Motion').properties;
    curve(c,m[0],[[a,[.5,.5]],[b,[x/1920,525/1080]]]);
    curve(c,m[1],[[a,100],[b,60]]);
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
 if(!example||s.videoTracks.numTracks<5)throw Error('缺少虚化参考或前景轨道');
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
   soften(placed[0],0,[[0,0],[42,42],[2696,42],[2738,0]]);
   var idx;
   for(idx=1;idx<=3;idx++)soften(placed[idx],idx,[[table[idx][1]-start,0],[1072,0],[1103,42],[2101,42],[2136,0]]);
   place(placed[1],395,451,487);place(placed[2],662,740,1433);
   var fades=[[1072,100],[1103,33],[1715,33],[1748,0],[2084,0],[2136,100],[2696,100],[2737,0]];
   alpha(placed[1],[[0,0],[32,100]].concat(fades));
   alpha(placed[2],[[608,0],[627,100]].concat(fades));
   alpha(placed[3],[[435,100],[603,100],[619,0],[698,0],[733,100]].concat(fades));
   alpha(placed[4],[[1072,0],[1100,100],[1713,100],[1731,0]]);
   alpha(placed[5],[[1732,0],[1753,100],[2082,100],[2100,0]]);
   s.setPlayerPosition(pos);save();
 }catch(err){for(i=placed.length-1;i>=0;i--)placed[i].remove(false,false);s.setPlayerPosition(pos);save();throw err;}
 return 'Installed '+start+' '+end;
})();
