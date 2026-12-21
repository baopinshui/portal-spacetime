(function(){
    var T=4233600000,a=89195,b=90098,p=app.project,s=p.activeSequence,root='D:/传送门/';
    var f=File(root+'剪辑/视频/第六节_门面和乐与参考时钟提示.png');
    var project=File(root+'剪辑/传送门.prproj'),bak=File(root+'tmp/chapter-six-clock-holonomy-tip/before.prproj');
    function tm(ticks){var t=new Time();t.ticks=String(ticks);return t;}
    function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}
    if(!s||s.name!=='传送门'||p.path!==project.fsName||Number(s.timebase)!==T||bak.exists||!f.exists)throw Error('工程或备份状态有变');
    var base=s.videoTracks[0],n=0,c,i,j;
    var cuts=[89195,89434,89647,89872,90098];
    for(i=0;i<base.clips.numItems;i++){
        c=base.clips[i];if(c.start.ticks/T>=a&&c.start.ticks/T<b){
            if(c.start.ticks/T!==cuts[n]||c.end.ticks/T!==cuts[n+1])throw Error('原有剪辑点有变');n++;
        }
    }
    if(n!==4)throw Error('四段有变');
    var lane=s.videoTracks[1];
    for(i=0;i<lane.clips.numItems;i++){c=lane.clips[i];if(c.start.ticks/T<b&&c.end.ticks/T>a)throw Error('V2已占用');}
    var pos=s.getPlayerPosition().ticks,placed=null;
    save();if(!project.copy(bak.fsName))throw Error('备份失败');
    var matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
    if(!matches.length){p.importFiles([f.fsName],true,p.rootItem,false);matches=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
    if(matches.length!==1)throw Error('导入失败');
    var item=matches[0],src=Number(item.getInPoint(1).ticks);
    item.setOutPoint(tm(src+(b-a)*T).seconds,1);
    if(Math.abs((Number(item.getOutPoint(1).ticks)-src)/T-(b-a))>1)throw Error('源时长');
    try{
        lane.overwriteClip(item,String(a*T));
        for(i=0;i<lane.clips.numItems;i++){c=lane.clips[i];if(c.start.ticks/T===a&&c.projectItem.nodeId===item.nodeId){placed=c;break;}}
        if(!placed)throw Error('未插入');if(placed.end.ticks/T!==b)placed.end=tm(b*T);
        if(placed.end.ticks/T!==b)throw Error('提示出点');
        var opacity=null;
        for(j=0;j<placed.components.numItems;j++){var fx=placed.components[j];if(fx.matchName==='AE.ADBE Opacity')opacity=fx.properties[0];}
        if(!opacity)throw Error('未找到不透明度');opacity.setTimeVarying(true);
        var L=b-a-1,keys=[[0,0],[3,10],[6,50],[9,90],[12,100],[L-12,100],[L-9,90],[L-6,50],[L-3,10],[L,0]];
        for(i=0;i<keys.length;i++){var t=tm(Number(placed.inPoint.ticks)+keys[i][0]*T);opacity.addKey(t);opacity.setValueAtKey(t,keys[i][1],false);}
        s.setPlayerPosition(pos);save();
    }catch(e){if(placed)placed.remove(false,false);s.setPlayerPosition(pos);save();throw e;}
    return 'Saved tip '+a+'..'+b;
})();
