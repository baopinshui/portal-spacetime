(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-title/',med='D:/传送门/剪辑/视频/';
if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('工程不符');
var old=File(med+'第八节_胡闹广相闪变传送门.mov'),updated=File(med+'第八节_胡闹广相闪变传送门_大字落印.mov');
var items=s.videoTracks[1].clips,item=null,span=null;
for(var i=0;i<items.numItems;i++){
    var c=items[i];if(Number(c.start.ticks)/T!==123652||Number(c.end.ticks)/T!==123919)continue;
    item=c.projectItem;span=c;
}
if(!item||!updated.exists||!item.canChangeMediaPath())throw Error('标题素材或剪点有变');
if(item.getMediaPath()===updated.fsName)return 'already updated';
if(item.getMediaPath()!==old.fsName)throw Error('原素材有变');
function save(){var v=p.save();if(v!==0&&v!==true)throw Error('保存失败');}
var uses=0;for(var n=0;n<p.sequences.numSequences;n++)for(var t=0;t<p.sequences[n].videoTracks.numTracks;t++){
    var clips=p.sequences[n].videoTracks[t].clips;
    for(var j=0;j<clips.numItems;j++)if(clips[j].projectItem&&clips[j].projectItem.nodeId===item.nodeId)uses++;
}
if(uses!==1)throw Error('标题另有引用');
save();var backup=File(dir+'大字标题修改前.prproj');if(!backup.exists&&!File(p.path).copy(backup.fsName))throw Error('备份失败');
try{
    item.changeMediaPath(updated.fsName,true);
    if(item.getMediaPath()!==updated.fsName||Number(item.getOutPoint(1).ticks)/T!==267||Number(span.outPoint.ticks)/T!==267)throw Error('媒体复核失败');
    save();
}catch(e){item.changeMediaPath(old.fsName,true);save();throw e;}
return 'updated V2, 123652..123919';
})()
