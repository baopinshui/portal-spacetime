(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,root='D:/传送门/',base=root+'剪辑/视频/',folder=root+'tmp/chapter-seven-plane-impact/';
 var cuts=[[1,111915,112166,'第七节_桌面俯视碰撞初态叠入.mp4'],[0,112166,112379,'第七节_二维尘埃与弹性方块同时受撞.mp4'],[0,112379,112657,'第七节_尘埃散开与弹性方块应力传播.mp4']];
 if(p.path!==File(root+'剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||s.timebase!=T)throw Error('工程不符');
 function at(v,a){var cs=s.videoTracks[v].clips;for(var i=0;i<cs.numItems;i++)if(cs[i].start.ticks/T===a)return cs[i];return null;}
 function effect(c,n){for(var i=0;i<c.components.numItems;i++)if(c.components[i].matchName===n)return c.components[i];throw Error('缺少 '+n);}
 function time(f){var t=new Time();t.ticks=String(f*T);return t;}
 function key(param,k,v){var t=time(k);param.addKey(t);param.setValueAtKey(t,v,false);}
 function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
 var old=at(0,111663),win=at(2,111663);
 if(!old||!win||old.end.ticks/T!==112166||win.end.ticks/T!==112166||old.name.indexOf('滚转尘埃出射延续背景')<0||win.name.indexOf('双门全景回放')<0)throw Error('前一镜已经更改');
 for(var v=0;v<s.videoTracks.numTracks;v++){var cs=s.videoTracks[v].clips;for(var j=0;j<cs.numItems;j++){
  var c=cs[j];if(c.start.ticks/T>=112657||c.end.ticks/T<=111915)continue;
  if((v===0||v===2)&&c.start.ticks/T===111663&&c.end.ticks/T===112166)continue;
  throw Error('区间已有其他素材 '+c.name);
 }}
 var previousBlur=effect(old,'AE.ADBE Gaussian Blur 2'),items=[],placed=[];
 save();var backup=File(folder+'before.prproj');if(!backup.exists&&!File(p.path).copy(backup.fsName))throw Error('备份失败');
 for(j=0;j<cuts.length;j++){
  var cut=cuts[j],file=File(base+cut[3]),matches=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
  if(!file.exists)throw Error('素材缺失 '+cut[3]);
  if(!matches.length){if(!p.importFiles([file.fsName],true,p.rootItem,false))throw Error('导入失败');matches=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
  if(matches.length!==1||matches[0].getInPoint(1).ticks/T!==0||matches[0].getOutPoint(1).ticks/T!==cut[2]-cut[1])throw Error('时长不符 '+cut[3]);items.push(matches[0]);
 }
 try{
  for(j=0;j<cuts.length;j++){cut=cuts[j];s.videoTracks[cut[0]].overwriteClip(items[j],String(cut[1]*T));c=at(cut[0],cut[1]);if(!c||c.projectItem.nodeId!==items[j].nodeId)throw Error('插入失败');placed.push(c);if(c.end.ticks/T!==cut[2])throw Error('出点不符');}
  var alpha=effect(placed[0],'AE.ADBE Opacity').properties[0];alpha.setTimeVarying(true);
  for(j=0;j<=20;j++){var u=j/20;key(alpha,j*9,100*u*u*(3-2*u));}
  app.enableQE();var qt=qe.project.getActiveSequence().getVideoTrackAt(1),qclip=null;
  for(j=0;j<qt.numItems;j++){var q=qt.getItemAt(j);if(q&&q.start&&q.start.ticks/T===111915&&q.end.ticks/T===112166)qclip=q;}
  var blurFX=qe.project.getVideoEffectByName(previousBlur.displayName);if(!qclip||!blurFX)throw Error('找不到叠化层模糊效果');qclip.addVideoEffect(blurFX);
  var dest=effect(placed[0],'AE.ADBE Gaussian Blur 2').properties,src=previousBlur.properties,offset=111915-111663;
  for(j=1;j<=2;j++)dest[j].setValue(src[j].getValue(),false);
  dest[0].setTimeVarying(true);key(dest[0],0,src[0].getValueAtTime(time(offset)));
  var keys=src[0].getKeys();
  for(j=0;j<keys.length;j++){var f=keys[j].ticks/T;if(f>=offset)key(dest[0],f-offset,src[0].getValueAtTime(keys[j]));}
  if(alpha.getValueAtTime(time(0))>.01||alpha.getValueAtTime(time(180))<99.99||dest[0].getValueAtTime(time(250))>.01)throw Error('叠化关键帧未生效');
  save();
 }catch(err){for(j=placed.length-1;j>=0;j--)placed[j].remove(false,false);save();throw err;}
 return 'installed '+cuts.length+' clips, 111915..112657';
})()
