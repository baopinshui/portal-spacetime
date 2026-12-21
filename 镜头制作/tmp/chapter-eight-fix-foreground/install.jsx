(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-fix-foreground/',med='D:/传送门/剪辑/视频/';
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==T)throw Error('工程不符');
var start=124275,end=124321,track=s.videoTracks[2],prev='第七节_引力演示小窗退场.mov',next='第八节_引力演示小窗_连续退场.mov';
function fr(t){return Math.round(Number(t.ticks)/T);}
function check(v,a,b,k,name){
    var clips=s.videoTracks[v].clips,hits=[];
    for(var i=0;i<clips.numItems;i++){var c=clips[i];if(fr(c.start)<b&&fr(c.end)>a)hits.push(c);}
    if(hits.length!==1)throw Error('剪点已变 '+v);
    var c=hits[0];
    if(fr(c.start)!==a||fr(c.end)!==b||fr(c.inPoint)!==k||fr(c.outPoint)!==k+b-a||c.disabled||c.getSpeed()!==1||c.projectItem.getMediaPath()!==File(med+name).fsName)throw Error('剪点已变 '+c.name);
    return c;
}
function neighbors(){
    check(1,124029,start,33,'第七节_无限下落_引力演示小窗.mov');
    check(1,start,124896,0,'第七节_重力箭头与等号.mov');
    check(0,start,124605,0,'第七节_匀加速双门与重力对照.mp4');
}
function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
neighbors();
var prior=check(2,start,end,0,prev),original=prior.projectItem;
if(track.isLocked()||prior.components.numItems>3)throw Error('V3 有锁定或其他效果 '+prior.components.numItems);
var file=File(med+next),backup=File(dir+'修复前景接缝前.prproj');
if(!file.exists||backup.exists)throw Error('请核对素材和备份');
save();
if(!File(p.path).copy(backup.fsName)||backup.length!==File(p.path).length)throw Error('备份失败');
var items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
if(!items.length){p.importFiles([file.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
if(items.length!==1 || fr(items[0].getInPoint(1))!==0 || fr(items[0].getOutPoint(1))!==end-start)throw Error('请核对时长');
var cursor=s.getPlayerPosition().ticks;
try{
    track.overwriteClip(items[0],String(start*T));
    check(2,start,end,0,next);
    neighbors();
    if(s.getPlayerPosition().ticks!==cursor)s.setPlayerPosition(cursor);
    save();
}catch(e){
    track.overwriteClip(original,String(start*T));
    s.setPlayerPosition(cursor);
    throw e;
}
return 'saved V3 124275..124320. Player position '+fr(s.getPlayerPosition());
})()
