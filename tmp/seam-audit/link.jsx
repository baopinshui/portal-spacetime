(function(){
    var project=app.project, seq=project.activeSequence, track=seq.videoTracks[0], T=Number(seq.timebase);
    if(project.path!=File("D:/传送门/剪辑/传送门.prproj").fsName || seq.name!="传送门")throw Error("工程或活动序列已切换");
    var paths=[["第一节_青绿桌面与双门_纸面修正.mp4", "第一节_青绿桌面与双门_纸面修正_接缝修正.mp4", 3623, 4339, 0], ["第一节_桌面上的传送门性质_侧视网格.mp4", "第一节_桌面上的传送门性质_侧视网格_接缝修正.mp4", 4339, 7240, 0], ["第一节_从双门到超立方体与半尺寸白纸.mp4", "第一节_从双门到超立方体与半尺寸白纸_接缝修正.mp4", 7240, 8074, 0], ["第一节_折纸构造与孔内跟拍_舒缓版.mp4", "第一节_折纸构造与孔内跟拍_舒缓版_接缝修正.mp4", 8074, 9198, 0], ["第一节_半柱面展平与红线_孔沿平滑.mp4", "第一节_半柱面展平与红线_孔沿平滑_接缝修正.mp4", 9198, 10019, 0], ["第一节_门旁测地线与平直门缘.mp4", "第一节_门旁测地线与平直门缘_接缝修正.mp4", 10019, 10982, 0], ["第一节_两处主曲率与门形状_连续运镜.mp4", "第一节_两处主曲率与门形状_连续运镜_接缝修正.mp4", 10982, 11512, 0], ["第一节_形状无关性插片_曲率图底色.mp4", "第一节_形状无关性插片_曲率图底色_接缝修正.mp4", 11512, 11923, 1], ["第一节_观察者与门面位置_双半柱面.mp4", "第一节_观察者与门面位置_双半柱面_接缝修正.mp4", 11923, 12525, 0]], media=[], done=[], result=[];
    for(var i=0;i<paths.length;i++){
        var r=paths[i];track=seq.videoTracks[r[4]];var old=File("D:/传送门/剪辑/视频/"+r[0]),fresh=File("D:/传送门/剪辑/视频/"+r[1]),match=null;
        if(!fresh.exists)throw Error(fresh.fsName);
        for(var j=0;j<track.clips.numItems;j++){
            var p=track.clips[j],item=p.projectItem;
            if(p.start.ticks/T==r[2] && p.end.ticks/T==r[3] && item.getMediaPath()==old.fsName){match=item;break;}
        }
        if(!match || !match.canChangeMediaPath())throw Error("当前时间线与检查结果不同 "+r[0]);
        media.push([match,old.fsName,fresh.fsName]);
    }
    try{
        for(var i=0;i<media.length;i++){var m=media[i];m[0].changeMediaPath(m[2],true);
            if(m[0].getMediaPath()!=m[2])throw Error("素材重连失败 "+m[2]);done.push(m);
            result.push(m[0].getMediaPath());}
        var status=project.save();if(status!==0 && status!==true)throw Error("保存结果 "+status);
        return result.join(" | ");
    }catch(e){for(var i=done.length-1;i>=0;i--)done[i][0].changeMediaPath(done[i][1],true);throw e;}
})();







