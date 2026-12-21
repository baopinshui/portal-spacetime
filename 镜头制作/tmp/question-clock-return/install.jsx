(function(){
    var p=app.project,s=p.activeSequence,T=Number(s.timebase);
    if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName || s.name!=='传送门' || T!==4233600000)throw Error('工程不符');
    var begin=47094,end=48153,fore=begin+72,foreEnd=begin+474;
    var base='D:/传送门/剪辑/视频/',track=s.videoTracks[0],upper=s.videoTracks[1];
    function at(n){var t=new Time();t.ticks=String(Math.round(n*T));return t;}
    function find(tr,start){for(var j=0;j<tr.clips.numItems;j++)if(tr.clips[j].start.ticks/T===start)return tr.clips[j];}
    function empty(tr,a,b){for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];if(c.start.ticks/T<b && c.end.ticks/T>a)throw Error('已有画面 '+c.name);}}
    function insert(tr,item,a,b){tr.overwriteClip(item,at(a).ticks);var c=find(tr,a);if(!c||c.projectItem.nodeId!==item.nodeId)throw Error('插入失败');placed.push(c);if(c.end.ticks/T!==b)c.end=at(b);if(c.end.ticks/T!==b)throw Error('落点错误');return c;}
    empty(track,begin,end);empty(upper,fore,foreEnd);
    var prev=find(track,46712),ref=find(upper,1078);
    if(!prev||prev.end.ticks/T!==begin||!ref||ref.projectItem.getMediaPath()!==File(base+'99f212f3-999b-4b92-aa36-34f518df5019.png').fsName)throw Error('没有找到参考镜头');
    var f=File(base+'第四节_重提原题_回到时间和乐.mp4');
    if(!f.exists)throw Error('缺少背景');
    var items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);
    if(!items.length){p.importFiles([f.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
    var placed=[];
    if(!items.length || Math.round((items[0].getOutPoint(1).ticks-items[0].getInPoint(1).ticks)/T)!==end-begin)throw Error('背景时长错误');
    try{
        insert(track,items[0],begin,end);
        var c=insert(upper,ref.projectItem,fore,foreEnd);
        var opacity;
        for(var j=0;j<c.components.numItems;j++)if(c.components[j].matchName==='AE.ADBE Opacity')opacity=c.components[j].properties[0];
        var keys=[[0,0],[6,7],[26,93],[32,100],[359,100],[366,94],[394,6],[401,0]];
        opacity.setTimeVarying(true);
        for(var k=0;k<keys.length;k++){var t=at(Number(c.inPoint.ticks)/T+keys[k][0]);opacity.addKey(t);opacity.setValueAtKey(t,keys[k][1],false);}
        var saved=p.save();if(saved!==true&&saved!==0)throw Error('保存失败');
        return [begin,end,fore,foreEnd,ref.projectItem.getMediaPath()].join(' | ');
    }catch(err){for(var j=placed.length-1;j>=0;j--)placed[j].remove(false,false);throw err;}
})();
