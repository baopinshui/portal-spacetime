(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,base='D:/传送门/剪辑/视频/';
    var proj=File('D:/传送门/剪辑/传送门.prproj'),bak=File('D:/传送门/tmp/chapter-five-v33-handoff/axis-right/before.prproj');
    if(!s||p.path!==proj.fsName||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('工程或序列不符');
    var rows=[[72404,72564,"第五节_俯视对齐双门乱码切换_38帧","A轴右移"],[72564,73094,"第五节_双门俯视下降合镜与升格_到位后半圈","A轴右移"]],changes=[];
    for(var j=0;j<rows.length;j++){
        var row=rows[j],old=File(base+row[2]+'.mp4'),fresh=File(base+row[2]+'_'+row[3]+'.mp4'),uses=0,match=null;
        if(!fresh.exists)throw Error(fresh.fsName);
        for(var q=0;q<p.sequences.numSequences;q++){
            var seq=p.sequences[q];
            for(var k=0;k<seq.videoTracks.numTracks;k++){
                var clips=seq.videoTracks[k].clips;
                for(var i=0;i<clips.numItems;i++){
                    var c=clips[i];
                    if(!c.projectItem||c.projectItem.getMediaPath()!==old.fsName)continue;
                    uses++;
                    if(seq.sequenceID===s.sequenceID&&k===0&&c.start.ticks/T===row[0]&&c.end.ticks/T===row[1]
                       &&c.inPoint.ticks/T===0&&c.outPoint.ticks/T===row[1]-row[0])match=c;
                }
            }
        }
        if(uses!==1||!match||!match.projectItem.canChangeMediaPath())throw Error('素材引用有变 '+row[2]);
        changes.push([match,old,fresh,row[0],row[1]]);
    }
    function save(){var ret=p.save();if(ret!==0&&ret!==true)throw Error('保存失败');}
    if(bak.exists)throw Error('本次改动已留存备份');
    var pos=s.getPlayerPosition().ticks,done=[];
    save();if(!proj.copy(bak.fsName))throw Error('备份失败');
    try{
        for(var i=0;i<changes.length;i++){
            var e=changes[i],clip=e[0],item=clip.projectItem;
            item.changeMediaPath(e[2].fsName,true);
            if(item.getMediaPath()!==e[2].fsName)throw Error('重连失败 '+e[2].fsName);
            done.push(e);
            if(clip.start.ticks/T!==e[3]||clip.end.ticks/T!==e[4]||item.getOutPoint(1).ticks/T!==e[4]-e[3])throw Error('重连后时长有变');
        }
        s.setPlayerPosition(pos/T>=72656 && pos/T<73094 ? pos : String((72404+464)*T));save();
    }catch(err){
        for(var j=done.length-1;j>=0;j--)done[j][0].projectItem.changeMediaPath(done[j][1].fsName,true);
        s.setPlayerPosition(pos);save();throw err;
    }
    return 'UPDATED '+done.length+' '+s.getPlayerPosition().ticks/T;
})();
