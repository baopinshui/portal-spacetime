(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/math-glyph-repair/';
 var project=File('D:/传送门/剪辑/传送门.prproj');
 if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==project.fsName)throw Error('活动序列不符');
 function read(name){var f=File(dir+name);f.encoding='UTF-8';if(!f.open('r'))throw Error(name);var a=JSON.parse(f.read());f.close();return a;}
 function frame(t){return Math.round(Number(t.ticks)/T);}
 function save(){var r=p.save();if(r!==true&&r!==0)throw Error('工程保存失败');}
 var rows=read('sources.json'),edits=[],changed=[],cursor=s.getPlayerPosition().ticks;
 function check(c,row){
  return frame(c.start)===row[1]&&frame(c.end)===row[2]&&frame(c.inPoint)===row[3]&&frame(c.outPoint)===row[3]+row[2]-row[1];
 }
 for(var j=0;j<rows.length;j++){
  var row=rows[j],old=File(row[4]),fresh=File(row[5]),clip=null,clips=s.videoTracks[row[0]].clips;
  if(!fresh.exists||!old.exists)throw Error('素材不全 '+old.name);
  for(var k=0;k<clips.numItems;k++){if(check(clips[k],row)){clip=clips[k];break;}}
  if(!clip)throw Error('剪点有变化 '+old.name);
  var m=clip.projectItem,media=m.getMediaPath();
  if(media===fresh.fsName)continue;
  if(media!==old.fsName||!m.canChangeMediaPath())throw Error('源媒体有变化 '+old.name);
  edits.push([clip,m,row,old,fresh,clip.name,m.name]);
 }
 save();
 var bak=File(dir+'修订前.prproj');if(!bak.exists&&!project.copy(bak.fsName))throw Error('备份失败');
 try{
  for(j=0;j<edits.length;j++){
   var e=edits[j],c=e[0],master=e[1];changed.push(e);
   master.changeMediaPath(e[4].fsName,true);
   if(master.getMediaPath()!==e[4].fsName||!check(c,e[2])||c.name!==e[5]||master.name!==e[6])throw Error('重连校验失败 '+e[4].name);
  }
  s.setPlayerPosition(cursor);save();
 }catch(err){
  for(j=changed.length-1;j>=0;j--){var e=changed[j];e[1].changeMediaPath(e[3].fsName,true);e[1].name=e[6];e[0].name=e[5];}
  s.setPlayerPosition(cursor);save();throw err;
 }
 var out=File(dir+'relinked.json');out.encoding='UTF-8';out.open('w');out.write(JSON.stringify({media:edits.length,frames:rows.length,cursor:frame(s.getPlayerPosition())}));out.close();return edits.length;
})()
