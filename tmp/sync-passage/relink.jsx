(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),a=22458,b=22961;
 var dir='D:/传送门/剪辑/视频/';
 var prev=File(dir+'第二节_水平直径剖面_抬纸近景仰视B层.mp4').fsName;
 var dest=File(dir+'第二节_水平直径剖面_仰视B层_门面配色.mp4');
 if(s.name!=='传送门'||T!==4233600000||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!dest.exists)throw Error('素材或序列不符');
 var hit=null,used=0;
 for(var k=0;k<p.sequences.numSequences;k++){var seq=p.sequences[k];for(var i=0;i<seq.videoTracks.numTracks;i++){var clips=seq.videoTracks[i].clips;for(var j=0;j<clips.numItems;j++){
 var c=clips[j];if(c.projectItem && c.projectItem.getMediaPath()===prev){used++;if(seq.sequenceID===s.sequenceID && i===0 && Number(c.start.ticks)===a*T && Number(c.end.ticks)===b*T && Number(c.inPoint.ticks)===0)hit=c;}
 }}}
 if(!hit||used!==1)throw Error('旧素材的剪辑位置或引用数发生变化 '+used);
 var item=hit.projectItem;if(!item.canChangeMediaPath())throw Error('素材不支持替换');
 var status=item.changeMediaPath(dest.fsName,true);
 if(item.getMediaPath()!==dest.fsName||Number(hit.start.ticks)!==a*T||Number(hit.end.ticks)!==b*T)throw Error('更新媒体失败 '+status);
 if(item.name==='第二节_水平直径剖面_抬纸近景仰视B层.mp4')item.name=dest.displayName;
 if(hit.name==='第二节_水平直径剖面_抬纸近景仰视B层.mp4')hit.name=dest.displayName;
 p.save();return 'verified';
})();
