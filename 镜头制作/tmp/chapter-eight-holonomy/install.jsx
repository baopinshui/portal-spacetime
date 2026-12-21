(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,folder='D:/传送门/剪辑/视频/',dir='D:/传送门/tmp/chapter-eight-holonomy/';
 var start=128332,end=128637,file=File(folder+'第八节_大小的和乐_Weyl几何_绕柱升格.mp4');
 if(!s||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==T)throw Error('工程或序列不符');
 var duration=s.end,ptr=s.getPlayerPosition().ticks,sel=s.getSelection(),markIn=s.getInPoint(),markOut=s.getOutPoint();
 function fr(t){return Math.round(Number(t.ticks)/T);}
 function interval(track,l,r){
   var c=track.clips,x=[];
   for(var j=0;j<c.numItems;j++)if(fr(c[j].start)<r&&fr(c[j].end)>l)x.push(c[j]);
   return x;
 }
 var v1=s.videoTracks[0];
 function verify(a,b,f){
   var got=interval(v1,a,b),c=got[0];
   if(got.length!==1||fr(c.start)!==a||fr(c.end)!==b||fr(c.inPoint)!==0||fr(c.outPoint)!==b-a||c.disabled||c.projectItem.getMediaPath()!==f.fsName)throw Error('片段发生变化 '+a);
   return c;
 }
 function neighbor(){verify(128132,start,File(folder+'第八节_尺度和乐公式.mp4'));}
 function gap(first){
   var i;
   for(i=first;i<s.videoTracks.numTracks;i++)if(interval(s.videoTracks[i],start,end).length)throw Error('目标有视频 V'+(i+1));
   for(i=0;i<s.audioTracks.numTracks;i++)if(interval(s.audioTracks[i],start,end).length)throw Error('目标有音频 A'+(i+1));
 }
 function save(){var result=p.save();if(result!==0&&result!==true)throw Error('保存失败');}
 function restore(){
   var now=s.getSelection(),j;
   for(j=0;j<now.length;j++)now[j].setSelected(0,0);
   for(j=0;j<sel.length;j++)sel[j].setSelected(1,1);
   s.setPlayerPosition(ptr);
 }
 neighbor();
 if(interval(v1,start,end).length){verify(start,end,file);return 'already installed';}
 gap(0);
 if(!file.exists||duration/T!==168438)throw Error('素材或序列长度不符');
 var disk=File(dir+'before-disk.prproj'),live=File(dir+'before-live.prproj');
 if(disk.exists||live.exists||!File(p.path).copy(disk.fsName))throw Error('磁盘备份未完成');
 save();
 if(!File(p.path).copy(live.fsName))throw Error('实时备份未完成');
 var hits=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);
 if(!hits.length){p.importFiles([file.fsName],true,p.rootItem,false);hits=p.rootItem.findItemsMatchingMediaPath(file.fsName,1);}
 if(hits.length!==1||hits[0].isOffline())throw Error('导入异常');
 var item=hits[0];
 if(fr(item.getInPoint(1))!==0||fr(item.getOutPoint(1))!==end-start)throw Error('素材长度不符');
 gap(0);neighbor();
 try{
    v1.overwriteClip(item,String(start*T));
    verify(start,end,file);
    gap(1);neighbor();
    if(Number(s.end)!==Number(duration)||s.getInPoint()!==markIn||s.getOutPoint()!==markOut)throw Error('序列长度或工作区改变');
    restore();save();
    return ['SAVED V1',start,end,fr(item.getOutPoint(1)),ptr/T,Number(s.end)/T,file.fsName].join(' ');
 }catch(err){
    var z=interval(v1,start,end);
    for(var i=z.length-1;i>=0;i--)if(z[i].projectItem.nodeId===item.nodeId)z[i].remove(false,false);
    restore();save();throw err;
 }
})()