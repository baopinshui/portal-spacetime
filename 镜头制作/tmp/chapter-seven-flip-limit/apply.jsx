(function(){
 var p=app.project,s=p.activeSequence,T=4233600000, media='D:/传送门/剪辑/视频/',dir='D:/传送门/tmp/chapter-seven-flip-limit/';
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('请打开传送门主序列');
 var f=File(dir+'media.json');f.encoding='UTF-8';f.open('r');var rows=JSON.parse(f.read());f.close();
 function frame(t){return Math.round(Number(t.ticks)/T);}
 var items=[],cursor=s.getPlayerPosition().ticks;
 for(var i=0;i<rows.length;i++){
   var row=rows[i],clips=s.videoTracks[row[0]].clips,found=null;
   for(var j=0;j<clips.numItems;j++){var c=clips[j];if(frame(c.start)<row[2]&&frame(c.end)>row[1]){
     if(found||frame(c.start)!==row[1]||frame(c.end)!==row[2]||frame(c.inPoint)!==0||frame(c.outPoint)!==row[2]-row[1]||c.disabled)throw Error('剪点已改变 '+row[1]);
     found=c;
   }}
   if(!found)throw Error('缺少镜头 '+row[1]);
   var oldFile=File(media+row[3]),newFile=File(media+row[4]),path=found.projectItem.getMediaPath();
   if(path!==oldFile.fsName&&path!==newFile.fsName)throw Error('素材已改变 '+path);
   items.push([found,oldFile,newFile,row,found.name,path]);
 }
 if(false)return '当前八个剪点与两轨已核实，播放头 '+frame(s.getPlayerPosition());
 // Relinking changes a master. Confirm every affected master is used by this shot alone.
 var counts={};for(i=0;i<items.length;i++)counts[items[i][0].projectItem.nodeId]=0;
 for(var m=0;m<p.sequences.numSequences;m++){
   var seq=p.sequences[m];for(j=0;j<seq.videoTracks.numTracks;j++){
     var group=seq.videoTracks[j].clips;
     for(var n=0;n<group.numItems;n++){var pi=group[n].projectItem;if(pi && counts[pi.nodeId]!==undefined)counts[pi.nodeId]++;}
   }
 }
 for(i=0;i<items.length;i++){
   var it=items[i];if(counts[it[0].projectItem.nodeId]!==1||!it[2].exists||!it[0].projectItem.canChangeMediaPath())throw Error('无法限定替换范围 '+it[3][4]);
 }
 function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
 save();var bak=File(dir+'改版前.prproj');if(!bak.exists&&!File(p.path).copy(bak.fsName))throw Error('备份失败');
 var changed=[];
 try{
  for(i=0;i<items.length;i++){
    var it=items[i],master=it[0].projectItem;if(master.getMediaPath()===it[2].fsName)continue;
    master.changeMediaPath(it[2].fsName,true);
    if(master.getMediaPath()!==it[2].fsName)throw Error('重新链接失败 '+it[3][4]);
    changed.push(it);it[0].name=it[3][4];
    if(frame(it[0].duration)!==it[3][2]-it[3][1])throw Error('持续时间不符');
  }
  s.setPlayerPosition(cursor);save();
 }catch(e){
  for(i=changed.length-1;i>=0;i--){it=changed[i];it[0].projectItem.changeMediaPath(it[5],true);it[0].name=it[4];}
  s.setPlayerPosition(cursor);save();throw e;
 }
 return '已核对并保存 '+changed.length+' 项';
})()

