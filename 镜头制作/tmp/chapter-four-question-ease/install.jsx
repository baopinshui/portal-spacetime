(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,base='D:/传送门/',folder=base+'剪辑/视频/';
    var pr=File(base+'剪辑/传送门.prproj');
    if(!s||p.path!==pr.fsName||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('活动工程不符');
    var v=s.videoTracks[0],overlay=s.videoTracks[1],origPos=s.getPlayerPosition().ticks;
    function tm(frame){var time=new Time();time.ticks=String(frame*T);return time;}
    function find(track,start,name){
        var path=File(folder+name).fsName;
        for(var j=0;j<track.clips.numItems;j++){var c=track.clips[j];if(Number(c.start.ticks)===start*T&&c.projectItem.getMediaPath()===path)return c;}
        return null;
    }
    function check(track,start,end,name){
        var c=find(track,start,name);
        if(!c||Number(c.end.ticks)!==end*T)throw Error('剪辑点错误 '+name);
        return c;
    }
    function importClip(name,frames){
        var f=File(folder+name),m=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
        if(!f.exists)throw Error(f.fsName);
        if(!m.length){p.importFiles([f.fsName],true,p.rootItem,false);m=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
        if(!m.length||Number(m[0].getInPoint(1).ticks)!==0||Number(m[0].getOutPoint(1).ticks)!==frames*T)throw Error('素材长度错误 '+name);
        return m[0];
    }
    function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
    var oldScene='第四节_立柱正视与棋盘方块出射.mp4',oldStill='第四节_三种出射_末帧定格.mp4',oldMark='第四节_三种出射_白色问号.png';
    var next='第五节_地面标题与双门标识.mp4',newScene='第四节_三种出射_渐慢至静止.mp4',newMark='第四节_三种出射_白色描边问号.mov';
    var donor=check(v,59360,59651,oldScene),stillItem=check(v,59651,59722,oldStill).projectItem;
    var markItem=check(overlay,59651,59722,oldMark).projectItem;
    check(v,59722,60144,next);
    if(Number(donor.inPoint.ticks)!==0||Number(donor.outPoint.ticks)!==291*T)throw Error('源镜头已修改');
    save();
    if(!pr.copy(base+'tmp/chapter-four-question-ease/before.prproj'))throw Error('备份失败');
    var scene=importClip(newScene,108),mark=importClip(newMark,71),vStarted=false,mStarted=false;
    try{
        vStarted=true;v.overwriteClip(scene,tm(59614).ticks);
        check(v,59614,59722,newScene);check(v,59360,59614,oldScene);check(v,59722,60144,next);
        mStarted=true;overlay.overwriteClip(mark,tm(59651).ticks);
        check(overlay,59651,59722,newMark);
        s.setPlayerPosition(tm(59691).ticks);save();
    }catch(e){
        if(mStarted&&!find(overlay,59651,oldMark)){
            overlay.overwriteClip(markItem,tm(59651).ticks);
            var c=find(overlay,59651,oldMark);if(c)c.end=tm(59722);
        }
        if(vStarted){
            var temp=find(v,59614,newScene);if(temp)temp.remove(false,false);
            var c=find(v,59360,oldScene);if(c&&Number(c.end.ticks)!==59651*T)c.end=tm(59651);
            if(!find(v,59651,oldStill))v.overwriteClip(stillItem,tm(59651).ticks);
        }
        s.setPlayerPosition(origPos);save();throw e;
    }
    return 'Saved eased tail 59614..59722 and question 59651..59722';
})();
