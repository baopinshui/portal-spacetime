(function(){
var p=app.project,s=p.activeSequence,F=File('D:/传送门/剪辑/传送门.prproj'),T=4233600000,dir='D:/传送门/tmp/chapter-nine-recap/';
if(!s||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||p.path!==F.fsName||Number(s.timebase)!==T||Number(s.end)!==171098*T)throw Error('请核对主工程与序列');
var jobs=[[0, 144099, 144983, "D:/传送门/剪辑/视频/第九节_凝胶与钢分屏拉远至动态分镜墙.mp4"], [0, 144983, 145385, "D:/传送门/剪辑/视频/第九节_分镜墙炸开_引力演示定格转清晰.mp4"], [1, 144442, 144782, "D:/传送门/剪辑/视频/逐帧无损/第九节_核心结论_第五节完整度规.mov"], [1, 145033, 145275, "D:/传送门/剪辑/视频/逐帧无损/第九节_胡闹广相闪变传送门_炸墙白字落印.mov"], [2, 144759, 145004, "D:/传送门/剪辑/视频/逐帧无损/第九节_问号变感叹号_与压暗同步消失.mov"]],first=144099,last=145385,sel=s.getSelection(),play=s.getPlayerPosition().ticks,low=s.getInPoint(),high=s.getOutPoint();
var sources=[],added=[],i,v,root='D:/传送门/剪辑/视频/';
function save(){var z=p.save();if(z!==0&&z!==true)throw Error('保存失败');}
function frame(t){return Number(t.ticks)/T;}
function overlaps(v,a,b){
 var list=s.videoTracks[v].clips,rows=[];
 for(var k=list.numItems-1;k>=0;k--){
  var item=list[k];
  if(frame(item.end)<=a)break;
  if(frame(item.start)<b)rows.push(item);
 }
 return rows;
}
function ensure(v,a,b,path,off){
 var arr=overlaps(v,a,b);if(arr.length!==1)throw Error('检查剪点 V'+(v+1)+' '+a+' '+arr.length);
 var u=arr[0];
 if(frame(u.start)!==a||frame(u.end)!==b||frame(u.inPoint)!==off||frame(u.outPoint)!==b-a+off||u.projectItem.getMediaPath()!==File(path).fsName||u.disabled||u.getSpeed()!==1||u.isSpeedReversed())throw Error('素材或剪点有变 '+a+' '+u.name);
 return u;
}
function neighbors(){
 ensure(0,143716,first,root+'第八节_凝胶与钢出射应力跟拍.mp4',0);
 ensure(1,143716,first,root+'逐帧无损/第八节_凝胶与钢出射应力跟拍_色标与参数.mov',0);
 ensure(0,last,145631,root+'第七节_无限下落_桌面叠化上下门.mp4',58);
 ensure(1,last,145631,root+'逐帧无损/第七节_无限下落_引力演示小窗.mov',33);
}
function checkGap(){
 neighbors();
 for(var j=0;j<s.videoTracks.numTracks;j++){
  if(j<3&&(s.videoTracks[j].isLocked()||s.videoTracks[j].isMuted()))throw Error('不可用轨道 V'+(j+1));
  if(overlaps(j,first,last).length)throw Error('已有画面 V'+(j+1));
 }
}
function restore(){
 var items=s.getSelection();
 for(var j=0;j<items.length;j++)items[j].setSelected(0,0);
 for(var j=0;j<sel.length;j++)sel[j].setSelected(1,1);
 s.setPlayerPosition(play);
}
function find(path){return p.rootItem.findItemsMatchingMediaPath(File(path).fsName,1);}
checkGap();
var incoming=[];
for(i=0;i<jobs.length;i++){
 var ff=File(jobs[i][3]);if(!ff.exists)throw Error('缺素材 '+ff.fsName);
 if(!find(ff.fsName).length)incoming.push(ff.fsName);
}
var backup=File(dir+'before-live.prproj');
if(backup.exists)throw Error('已备份');
save();if(!F.copy(backup.fsName)||backup.length!==F.length)throw Error('备份失败');
try{
 if(incoming.length)p.importFiles(incoming,true,p.rootItem,false);
 for(i=0;i<jobs.length;i++){
   var row=jobs[i],src=find(row[3]);
   if(src.length!==1||src[0].isOffline()||frame(src[0].getInPoint(1))!==0||frame(src[0].getOutPoint(1))!==row[2]-row[1])throw Error('不符合素材帧数 '+row[3]);
   sources.push(src[0]);
 }
 checkGap();
 for(i=0;i<jobs.length;i++){
   var row=jobs[i];
   s.videoTracks[row[0]].overwriteClip(sources[i],String(row[1]*T));
   var cur=overlaps(row[0],row[1],row[2]);
   if(cur.length===1&&cur[0].projectItem.nodeId===sources[i].nodeId)added.push(cur[0]);
   ensure(row[0],row[1],row[2],row[3],0);
 }
 if(added.length!==5||s.getInPoint()!==low||s.getOutPoint()!==high||Number(s.end)!==171098*T)throw Error('序列边界变动');
 neighbors();
 restore();save();
}catch(err){
 for(var k=added.length-1;k>=0;k--)added[k].remove(false,false);
 restore();throw err;
}
return ['saved',added.length,'clips',first,last,'CTI',play/T].join(' ');
})()
