(function(){
    var project=app.project, sequence=project.activeSequence, T=4233600000;
    var dir='D:/传送门/tmp/chapter-seven-voxel-exit/', media='D:/传送门/剪辑/视频/';
    if(!sequence||sequence.name!=='传送门'||project.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(sequence.timebase)!==T)throw Error('主序列不符');
    var f=File(dir+'edits.json');f.encoding='UTF-8';f.open('r');var rows=JSON.parse(f.read());f.close();
    function frame(t){return Math.round(Number(t.ticks)/T);}
    function inRange(v,lo,hi){
        var group=sequence.videoTracks[v].clips,hits=[];
        for(var j=0;j<group.numItems;j++){var c=group[j];if(frame(c.start)<hi&&frame(c.end)>lo)hits.push(c);}
        return hits;
    }
    function exact(c,row){
        return c&&frame(c.start)===row[0]&&frame(c.end)===row[1]&&frame(c.inPoint)===0&&frame(c.outPoint)===row[1]-row[0]&&!c.disabled;
    }
    function validSave(){var r=project.save();if(r!==0&&r!==true)throw Error('无法保存');}
    var stages=[],masters=[],counts={},cursor=sequence.getPlayerPosition().ticks;
    for(var i=0;i<rows.length;i++){
        var row=rows[i],dest=File(media+row[2]),old=row[3]?File(media+row[3]):null,tracks=inRange(row[4],row[0],row[1]);
        if(!dest.exists)throw Error('缺少素材 '+row[2]);
        if(tracks.length===0 && !old){stages.push({row:row,dest:dest});continue;}
        if(tracks.length!==1||!exact(tracks[0],row))throw Error('剪点变动 '+row[0]);
        var c=tracks[0],item=c.projectItem,source=item.getMediaPath();
        if(source===dest.fsName){stages.push(null);continue;}
        if(!old||source!==old.fsName||!item.canChangeMediaPath())throw Error('素材已变动 '+row[2]);
        counts[item.nodeId]=0;stages.push({row:row,dest:dest,old:old,c:c,original:c.name});
    }
    for(var s=0;s<project.sequences.numSequences;s++){
        var seq=project.sequences[s];
        for(var v=0;v<seq.videoTracks.numTracks;v++){var clips=seq.videoTracks[v].clips;for(var j=0;j<clips.numItems;j++){
            var master=clips[j].projectItem;if(master&&counts[master.nodeId]!==undefined)counts[master.nodeId]++;
        }}
    }
    for(var id in counts)if(counts[id]!==1)throw Error('此素材另有引用');
    for(var v=2;v<sequence.videoTracks.numTracks;v++)if(inRange(v,118654,119105).length)throw Error('新镜头上方另有素材');
    validSave();var backup=File(dir+'修改前.prproj');if(!backup.exists && !File(project.path).copy(backup.fsName))throw Error('备份失败');
    for(i=0;i<stages.length;i++){
       var st=stages[i];if(!st||st.old)continue;
       var hits=project.rootItem.findItemsMatchingMediaPath(st.dest.fsName,1);
       if(!hits.length){project.importFiles([st.dest.fsName],true,project.rootItem,false);hits=project.rootItem.findItemsMatchingMediaPath(st.dest.fsName,1);}
       if(hits.length!==1||frame(hits[0].getInPoint(1))!==0||frame(hits[0].getOutPoint(1))!==st.row[1]-st.row[0])throw Error('导入时长不符 '+st.row[2]);
       st.master=hits[0];
    }
    var relinked=[],inserted=[];
    try{
        for(i=0;i<stages.length;i++){
            var st=stages[i];if(!st)continue;var row=st.row;
            if(st.old){
                st.c.projectItem.changeMediaPath(st.dest.fsName,true);
                if(st.c.projectItem.getMediaPath()!==st.dest.fsName)throw Error('重连失败');
                relinked.push(st);st.c.name=row[2];
            }else{
                sequence.videoTracks[row[4]].overwriteClip(st.master,String(row[0]*T));
                var added=inRange(row[4],row[0],row[1]);for(j=0;j<added.length;j++)if(added[j].projectItem.nodeId===st.master.nodeId)inserted.push(added[j]);
            }
            var now=inRange(row[4],row[0],row[1]);
            if(now.length!==1||!exact(now[0],row)||now[0].projectItem.getMediaPath()!==st.dest.fsName)throw Error('验收不符 '+row[2]);
        }
        sequence.setPlayerPosition(cursor);validSave();
    }catch(err){
        for(i=inserted.length-1;i>=0;i--)inserted[i].remove(false,false);
        for(i=relinked.length-1;i>=0;i--){st=relinked[i];st.c.projectItem.changeMediaPath(st.old.fsName,true);st.c.name=st.original;}
        sequence.setPlayerPosition(cursor);validSave();throw err;
    }
    return '已保存并核实：替换 '+relinked.length+' 个画面，新增 '+inserted.length+' 个时间线素材，结束帧 119105';
})()
