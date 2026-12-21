(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,start=73973,end=74529,last=end-start-1,base='D:/传送门/剪辑/视频/';
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('工程不符');
 function tm(f){var t=new Time();t.ticks=String(Math.round(f*T));return t;}
 var overlay=s.videoTracks[1],tr=s.videoTracks[2],present=false;
 for(var j=0;j<overlay.clips.numItems;j++){var n=overlay.clips[j];if(n.start.ticks/T===73048&&n.end.ticks/T===end&&n.projectItem.getMediaPath()===File(base+'第五节_非惯性门完整度规.png').fsName)present=true;}
 if(!present)throw Error('度规图层时点不符');
 for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];if(c.start.ticks/T<end+2&&c.end.ticks/T>start)throw Error('V3已有内容');}
 var f=File(base+'第五节_门急动度与角加速度提示.png');if(!f.exists)throw Error('缺少提示');
 var found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);if(!found.length){p.importFiles([f.fsName],true,p.rootItem,false);found=p.rootItem.findItemsMatchingMediaPath(f.fsName,1);}
 if(found.length!==1)throw Error('找不到素材');var it=found[0],off=Number(it.getInPoint(1).ticks)/T;it.setOutPoint(tm(off+end-start).seconds,1);
 if(Math.abs((Number(it.getOutPoint(1).ticks)-Number(it.getInPoint(1).ticks))/T-(end-start))>3)throw Error('静帧素材长度不符');
 var pos=s.getPlayerPosition().ticks,placed=null;
 try{
 tr.overwriteClip(it,tm(start).ticks);for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];if(c.start.ticks/T===start&&c.projectItem.nodeId===it.nodeId)placed=c;}
 if(!placed)throw Error('未能插入');if(placed.end.ticks/T!==end)placed.end=tm(end);if(placed.end.ticks/T!==end)throw Error('提示剪辑长度不符');
 var opacity=null;for(var j=0;j<placed.components.numItems;j++){var fx=placed.components[j];if(fx.matchName==='AE.ADBE Opacity'||fx.displayName==='不透明度'||fx.displayName==='Opacity')opacity=fx.properties[0];}
 opacity.setTimeVarying(true);off=Number(placed.inPoint.ticks)/T;
 var keys=[[0,12],[4,48],[8,88],[12,100],[last-24,100],[last-19,94],[last-12,50],[last-5,6],[last,0]];
 for(var k=0;k<keys.length;k++){var t=tm(off+keys[k][0]);opacity.addKey(t);opacity.setValueAtKey(t,keys[k][1],k===keys.length-1);}
 s.setPlayerPosition(pos);var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');return 'TIP '+placed.start.ticks/T+' '+placed.end.ticks/T;
 }catch(e){if(placed)placed.remove(false,false);s.setPlayerPosition(pos);throw e;}
})();
