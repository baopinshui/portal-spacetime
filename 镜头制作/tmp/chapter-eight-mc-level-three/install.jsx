(function(){
var p=app.project,s=p.activeSequence,T=4233600000,home='D:/传送门/tmp/chapter-eight-mc-level-three/',folder='D:/传送门/剪辑/视频/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||Number(s.end)/T!==168176)throw Error('Unexpected sequence');
var f=File(home+'rows.json');f.encoding='UTF8';if(!f.open('r'))throw Error('missing manifest');var rows=eval('('+f.read()+')');f.close();
function fr(t){return Math.round(Number(t.ticks)/T);}
function clips(v,a,b){var ar=[],c=s.videoTracks[v].clips;for(var j=0;j<c.numItems;j++)if(fr(c[j].start)<b&&fr(c[j].end)>a)ar.push(c[j]);return ar;}
function path(n){return File(folder+n).fsName;}
function eq(c,r){return fr(c.start)===r[1]&&fr(c.end)===r[2]&&fr(c.inPoint)===r[4]&&fr(c.outPoint)===r[5]&&c.projectItem.getMediaPath()===path(r[3])&&!c.disabled;}
function save(){var r=p.save();if(!(r===0||r===true))throw Error('save failed');}
var prev=clips(0,123755,123756),next=clips(0,124272,124273);
if(prev.length!==1||!eq(prev[0],[0,122743,123756,'第八节_口袋维度_延续答案桌面.mp4',0,1013])||next.length!==1||!eq(next[0],[0,124272,124615,'第八节_不可能的_延续答案桌面.mp4',0,343]))throw Error('Reference shots changed');
var left=clips(1,123755,123756),right=clips(1,124272,124273);
if(left.length!==1||!eq(left[0],[1,122930,123756,'第八节_口袋维度引片淡出.mov',0,826])||right.length!==1||!eq(right[0],[1,124272,124615,'第八节_口袋维度引片淡出.mov',826,1169]))throw Error('Adjacent windows changed');
var priorSelected=prev[0].isSelected();
var v,i,j,r,c,m,masters={},inserted=[],cursor=s.getPlayerPosition().ticks;
for(v=0;v<s.videoTracks.numTracks;v++)if(clips(v,123756,124272).length)throw Error('Non-empty destination '+(v+1));
var backup=File(home+'install-before.prproj');if(backup.exists)throw Error('already backed up');save();if(!File(p.path).copy(backup.fsName))throw Error('backup failure');
function range(m,l,h){
 if(fr(m.getInPoint(1))!==l)m.setInPoint(String(l*T),4);
 if(fr(m.getOutPoint(1))!==h)m.setOutPoint(String(h*T),4);
 if(fr(m.getInPoint(1))!==l||fr(m.getOutPoint(1))!==h)throw Error('range failed '+fr(m.getInPoint(1))+'..'+fr(m.getOutPoint(1))+' intended '+l+'..'+h);
}
for(i=0;i<rows.length;i++){
 r=rows[i];if(masters[r[3]])continue;
 var file=File(folder+r[3]);if(!file.exists)throw Error('file missing '+r[3]);
 var hits=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
 if(!hits.length){p.importFiles([file.fsName],true,p.rootItem,false);hits=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
 if(hits.length!==1||hits[0].isOffline())throw Error('master '+hits.length+' '+r[3]);
 m=hits[0];if(fr(m.getInPoint(1))!==0||fr(m.getOutPoint(1))!==r[6])throw Error('unexpected source range '+r[3]+' '+fr(m.getInPoint(1))+'..'+fr(m.getOutPoint(1)));
 masters[r[3]]=m;
}
try{
 for(i=0;i<rows.length;i++){
  r=rows[i];m=masters[r[3]];
  try{
   range(m,r[4],r[5]);
   s.videoTracks[r[0]].overwriteClip(m,String(r[1]*T));
   c=clips(r[0],r[1],r[2]);for(j=0;j<c.length;j++)if(c[j].projectItem.nodeId===m.nodeId)inserted.push(c[j]);
   if(c.length!==1||!eq(c[0],r))throw Error('timeline mismatch '+r[3]+' '+(c.length? [fr(c[0].start),fr(c[0].end),fr(c[0].inPoint),fr(c[0].outPoint)]:0));
  }finally{range(m,0,r[6]);}
 }
 var log=[];
 for(i=0;i<rows.length;i++){r=rows[i];c=clips(r[0],r[1],r[2]);if(c.length!==1||!eq(c[0],r))throw Error('recheck failed '+r[3]);log.push([r[0]+1,fr(c[0].start),fr(c[0].end),fr(c[0].inPoint),fr(c[0].outPoint),c[0].name]);}
 if(Number(s.end)/T!==168176)throw Error('sequence duration changed');
 if(priorSelected&&!prev[0].isSelected())prev[0].setSelected(1,1);s.setPlayerPosition(cursor);save();
 return 'SAVED '+cursor/T+' '+log.join('\n');
}catch(e){for(i=inserted.length-1;i>=0;i--)inserted[i].remove(false,false);s.setPlayerPosition(cursor);save();throw e;}
})()