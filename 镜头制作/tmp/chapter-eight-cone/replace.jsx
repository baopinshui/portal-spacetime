(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-cone/',folder='D:/传送门/剪辑/视频/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||Number(s.end)/T!==168176||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1')throw Error('Sequence changed');
var f=File(dir+'paperrows.json');f.encoding='UTF8';if(!f.open('r'))throw Error('manifest');var rows=eval('('+f.read()+')');f.close();
function fr(t){return Math.round(Number(t.ticks)/T);}
function clips(v,a,b){var ar=[],c=s.videoTracks[v].clips;for(var j=0;j<c.numItems;j++)if(fr(c[j].start)<b&&fr(c[j].end)>a)ar.push(c[j]);return ar;}
function path(n){return File(folder+n).fsName;}
function check(v,a,b,n,off){var arr=clips(v,a,b),c=arr[0];if(arr.length!==1||fr(c.start)!==a||fr(c.end)!==b||fr(c.inPoint)!==off||fr(c.outPoint)!==b-a+off||c.projectItem.getMediaPath()!==path(n)||c.disabled)throw Error('Unexpected shot V'+(v+1)+' @'+a+' '+n);return c;}
function save(){var r=p.save();if(!(r===0||r===true))throw Error('save failed');}
function adjacent(){
 check(0,123756,124272,'第八节_口袋维度_延续答案桌面.mp4',0);
 check(0,125171,125410,'第八节_有限厚度门与尘埃.mp4',0);
 check(1,124272,124615,'逐帧无损/第八节_口袋维度引片淡出.mov',826);
 check(2,124444,124615,'逐帧无损/第八节_口袋维度红叉淡出.mov',0);
}
adjacent();
if(rows.length!==3||rows[0][0]!==124272||rows[0][1]!==124615||rows[1][0]!==124615||rows[1][1]!==124906||rows[2][0]!==124906||rows[2][1]!==125171)throw Error('manifest bounds');
check(0,124906,125171,rows[2][2],0); rows.pop();
var prior=['第八节_方块淡出与锥形孔显现.mp4','第八节_锥形孔环绕与梯形展开.mp4'],orig=[],priorIDs=[],was=[];
var i,r,c,v,m,hits,masters=[],cursor=s.getPlayerPosition().ticks,backup=File(dir+'before-stock.prproj'),sel=s.getSelection();
if(backup.exists)throw Error('backup already exists');
for(i=0;i<rows.length;i++){
 r=rows[i];c=check(0,r[0],r[1],prior[i],0);m=c.projectItem;
 if(fr(m.getInPoint(1))!==0||fr(m.getOutPoint(1))!==r[1]-r[0])throw Error('old master range');
 orig.push(m);priorIDs.push(c.nodeId);was.push(c.isSelected());
}
var keep=[];
for(i=0;i<sel.length;i++)if(sel[i].nodeId!==priorIDs[0]&&sel[i].nodeId!==priorIDs[1])keep.push(sel[i]);
save();if(!File(p.path).copy(backup.fsName))throw Error('backup failed');
for(i=0;i<rows.length;i++){
 r=rows[i];var file=File(folder+r[2]);if(!file.exists)throw Error('missing '+r[2]);
 hits=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
 if(!hits.length){p.importFiles([file.fsName],true,p.rootItem,false);hits=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
 if(hits.length!==1||hits[0].isOffline())throw Error('master '+r[2]);
 m=hits[0];if(fr(m.getInPoint(1))!==0||fr(m.getOutPoint(1))!==r[1]-r[0])throw Error('source range '+r[2]);
 masters.push(m);
}
function restore(){
 var selected=s.getSelection(),j;
 for(j=0;j<selected.length;j++)selected[j].setSelected(0,0);
 for(j=0;j<keep.length;j++)keep[j].setSelected(1,1);
 for(j=0;j<rows.length;j++)if(was[j])clips(0,rows[j][0],rows[j][1])[0].setSelected(1,1);
 s.setPlayerPosition(cursor);
}
try{
 var log=[];
 for(i=0;i<rows.length;i++){
  r=rows[i];s.videoTracks[0].overwriteClip(masters[i],String(r[0]*T));
  c=check(0,r[0],r[1],r[2],0);
  log.push([fr(c.start),fr(c.end),c.name]);
 }
 adjacent();for(i=0;i<rows.length;i++){r=rows[i];check(0,r[0],r[1],r[2],0);}
 if(Number(s.end)/T!==168176)throw Error('sequence duration');
 restore();save();
 return 'SAVED '+cursor/T+' '+log.join('\n');
}catch(e){
 for(i=rows.length-1;i>=0;i--){
  r=rows[i];var a=clips(0,r[0],r[1]);
  if(!a.length||a[0].projectItem.nodeId===masters[i].nodeId)s.videoTracks[0].overwriteClip(orig[i],String(r[0]*T));
  check(0,r[0],r[1],prior[i],0);
 }
 restore();save();throw e;
}
})()