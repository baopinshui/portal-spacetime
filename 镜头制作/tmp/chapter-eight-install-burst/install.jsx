(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-install-burst/',med='D:/传送门/剪辑/视频/';
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==T)throw Error('工程不符');
var rows=[[0,123627,124029,'第八节_分镜墙炸开_引力演示定格转清晰.mp4'],[1,123677,123919,'第八节_胡闹广相闪变传送门_炸墙白字落印.mov'],[2,123403,123648,'第八节_问号变感叹号_与压暗同步消失.mov']];
var old=[[0,122743,124029,'第八节_历节动态分镜回顾与回推.mp4'],[1,123652,123919,'第八节_胡闹广相闪变传送门_大字落印.mov'],[2,123403,123641,'第八节_问号变为感叹号.mov']];
var cursor=s.getPlayerPosition().ticks,ori=[],masters=[],changed=[];
function fr(t){return Math.round(Number(t.ticks)/T);}
function overlapping(v,a,b){var clips=s.videoTracks[v].clips,out=[];for(var i=0;i<clips.numItems;i++){var c=clips[i];if(fr(c.start)<b&&fr(c.end)>a)out.push(c);}return out;}
function verify(r,offset){
    var hits=overlapping(r[0],r[1],r[2]);if(hits.length!==1)throw Error('片段数量不符 V'+(r[0]+1)+' '+r[1]+' '+hits.length);
    var c=hits[0],at=offset||0;
    if(fr(c.start)!==r[1]||fr(c.end)!==r[2]||fr(c.inPoint)!==at||fr(c.outPoint)!==at+r[2]-r[1]||c.disabled||c.getSpeed()!==1||c.projectItem.getMediaPath()!==File(med+r[3]).fsName)throw Error('V'+(r[0]+1)+' 核对失败 '+c.name+' '+[fr(c.start),fr(c.end),fr(c.inPoint),fr(c.outPoint)].join(','));
    return c;
}
function save(){var v=p.save();if(v!==0&&v!==true)throw Error('保存失败');}
function neighbors(){
 verify([0,124029,124275,'第七节_无限下落_桌面叠化上下门.mp4'],58);
 verify([1,124029,124275,'第七节_无限下落_引力演示小窗.mov'],33);
 verify([1,123086,123426,'第八节_核心结论_第五节完整度规.mov']);
}
neighbors();
for(var i=0;i<3;i++){
    var c=verify(old[i]);
    if(s.videoTracks[i].isLocked && s.videoTracks[i].isLocked())throw Error('轨道锁定 V'+(i+1));
    if(!File(med+rows[i][3]).exists)throw Error('视频文件缺失');
    ori.push(c.projectItem);
}
if(overlapping(2,123641,123648).length)throw Error('标点尾部剪点有变');
save();
var backup=File(dir+'炸墙写入前.prproj');
if(backup.exists||!File(p.path).copy(backup.fsName)||backup.length!==File(p.path).length)throw Error('备份已存在或拷贝失败');
for(var j=0;j<rows.length;j++){
    var row=rows[j],file=File(med+row[3]);
    var hits=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
    if(!hits.length){p.importFiles([file.fsName],true,p.rootItem,false);hits=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
    if(hits.length!==1||fr(hits[0].getInPoint(1))!==0||fr(hits[0].getOutPoint(1))!==row[2]-row[1])throw Error('时长核对失败 '+row[3]);
    masters.push(hits[0]);
}
try{
 for(var v=0;v<3;v++){
    var r=rows[v];
    changed.push(v);
    s.videoTracks[v].overwriteClip(masters[v],String(r[1]*T));
    verify(r);
    if(v===0)verify([0,122743,123627,old[0][3]]);
    if(v===1){
        var lead=verify([1,123652,123677,old[1][3]]);
        lead.remove(false,false);
        if(overlapping(1,123652,123677).length)throw Error('原落印前段仍存在');
    }
 }
 for(var q=0;q<3;q++) verify(rows[q]);
 neighbors();s.setPlayerPosition(cursor);save();
}catch(e){
    for(var h=changed.length-1;h>=0;h--){
        var v=changed[h],r=rows[v],left=overlapping(v,r[1],r[2]);
        for(var k=0;k<left.length;k++)if(left[k].projectItem.nodeId===masters[v].nodeId)left[k].remove(false,false);
        s.videoTracks[v].overwriteClip(ori[v],String(old[v][1]*T));
    }
    s.setPlayerPosition(cursor);throw e;
}
return 'saved 3 layers, original playhead '+Number(cursor)/T;
})()
