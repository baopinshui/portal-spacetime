(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-tip-leader/',med='D:/传送门/剪辑/视频/';
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==T)throw Error('工程不符');
var tr=s.videoTracks[0],cuts=[126122,126894,127332],prev=['第八节_路径积分与多值引力势_固定引线.mp4','第八节_纸面数值解与力线_固定引线接续.mp4'],next=['第八节_路径积分与多值引力势_末端随动.mp4','第八节_纸面数值解与力线_末端随动接续.mp4'];
function fr(t){return Math.round(Number(t.ticks)/T);}
function check(a,b,name){
    var clips=tr.clips,hits=[];
    for(var i=0;i<clips.numItems;i++){var c=clips[i];if(fr(c.start)<b&&fr(c.end)>a)hits.push(c);}
    if(hits.length!==1)throw Error('剪点已变 '+a);
    var c=hits[0];
    if(fr(c.start)!==a||fr(c.end)!==b||fr(c.inPoint)!==0||fr(c.outPoint)!==b-a||c.disabled||c.getSpeed()!==1||c.projectItem.getMediaPath()!==File(med+name).fsName)throw Error('剪点已变 '+c.name);
    return c;
}
function edges(){
    check(126060,cuts[0],'第七节_自由落体右推桌面黄蓝双线.mp4');
    check(cuts[2],127966,'第七节_势图虚焦接续自由落体.mp4');
}
function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
edges();
if(tr.isLocked())throw Error('V1 已锁定');
var backup=File(dir+'引线改为跟随末端前.prproj'),olds=[],news=[],touched=0;
if(backup.exists)throw Error('备份已存在');
for(var i=0;i<2;i++){
    var clip=check(cuts[i],cuts[i+1],prev[i]);
    if(clip.components.numItems>3||!File(med+next[i]).exists)throw Error('请核对效果和文件 '+i);
    olds.push(clip.projectItem);
}
save();
if(!File(p.path).copy(backup.fsName)||backup.length!==File(p.path).length)throw Error('备份失败');
for(var i=0;i<2;i++){
    var file=File(med+next[i]),items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
    if(!items.length){p.importFiles([file.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
    if(items.length!==1 || fr(items[0].getInPoint(1))!==0 || fr(items[0].getOutPoint(1))!==cuts[i+1]-cuts[i])throw Error('请核对时长 '+i);
    news.push(items[0]);
}
var cursor=s.getPlayerPosition().ticks;
try{
    for(var j=0;j<2;j++){
        touched=j+1;
        tr.overwriteClip(news[j],String(cuts[j]*T));
        check(cuts[j],cuts[j+1],next[j]);
    }
    edges();
    for(var j=0;j<2;j++)check(cuts[j],cuts[j+1],next[j]);
    if(s.getPlayerPosition().ticks!==cursor)s.setPlayerPosition(cursor);
    save();
}catch(e){
    for(var h=touched-1;h>=0;h--)tr.overwriteClip(olds[h],String(cuts[h]*T));
    s.setPlayerPosition(cursor);
    throw e;
}
return 'saved V1 paper and field intro. Player position '+fr(s.getPlayerPosition());
})()
