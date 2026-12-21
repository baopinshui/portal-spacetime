(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-title/',media='D:/传送门/剪辑/视频/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('工程不符');
var rows=[[122743, 124029, "第八节_历节动态分镜回顾与回推.mp4", 0], [123086, 123426, "第八节_核心结论_第五节完整度规.mov", 1], [123403, 123641, "第八节_问号变为感叹号.mov", 2], [123652, 123919, "第八节_胡闹广相闪变传送门.mov", 1]],start=122743,end=124029,masters=[],inserted=[],cursor=s.getPlayerPosition().ticks;
function fr(t){return Math.round(Number(t.ticks)/T);}
function overlapping(v,a,b){var clips=s.videoTracks[v].clips,out=[];for(var i=0;i<clips.numItems;i++){var c=clips[i];if(fr(c.start)<b&&fr(c.end)>a)out.push(c);}return out;}
function save(){var r=p.save();if(r!==0&&r!==true)throw Error('未能保存');}
var prev=overlapping(0,start-1,start),next=overlapping(0,end,end+1);
if(prev.length!==1||fr(prev[0].end)!==start||next.length!==1||fr(next[0].start)!==end||fr(next[0].inPoint)!==58)throw Error('相邻镜头剪点已改动');
for(var v=0;v<s.videoTracks.numTracks;v++)if(overlapping(v,start,end).length)throw Error('目标区域已有画面 V'+(v+1));
save();var backup=File(dir+'编辑前.prproj');if(!backup.exists&&!File(p.path).copy(backup.fsName))throw Error('未能备份');
for(var i=0;i<rows.length;i++){
    var r=rows[i],path=File(media+r[2]);
    var hits=p.rootItem.findItemsMatchingMediaPath(path.fsName,1);
    if(!hits.length){p.importFiles([path.fsName],true,p.rootItem,false);hits=p.rootItem.findItemsMatchingMediaPath(path.fsName,1);}
    if(hits.length!==1||fr(hits[0].getInPoint(1))!==0||fr(hits[0].getOutPoint(1))!==r[1]-r[0])throw Error('素材时长不符 '+r[2]);
    masters.push(hits[0]);
}
try{
for(var j=0;j<rows.length;j++){
    var r=rows[j];s.videoTracks[r[3]].overwriteClip(masters[j],String(r[0]*T));
    var hits=overlapping(r[3],r[0],r[1]);
    if(hits.length!==1||hits[0].projectItem.nodeId!==masters[j].nodeId)throw Error('写入位置不符 '+r[2]);
    inserted.push(hits[0]);
    if(fr(hits[0].start)!==r[0]||fr(hits[0].end)!==r[1]||hits[0].disabled)throw Error('片段剪点不符 '+r[2]);
}s.setPlayerPosition(cursor);save();
}catch(e){for(var j=inserted.length-1;j>=0;j--)inserted[j].remove(false,false);s.setPlayerPosition(cursor);save();throw e;}
return 'saved '+rows.length+' layers';
})()
