(function(){
 var p=app.project,s=p.activeSequence,dir='D:/传送门/剪辑/视频/',n='第四节_时间机器_对钟与擦过过去的自己',old=File(dir+n+'.mp4'),f=File(dir+n+'_无分屏文字.mp4');
 if(!s||s.name!=='传送门'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!f.exists)throw Error('目标工程或素材不符');
 var it=null,tr=s.videoTracks[0],clip=null;
 for(var i=0;i<tr.clips.numItems;i++){
  var c=tr.clips[i];if(c.projectItem.getMediaPath()===old.fsName){it=c.projectItem;clip=c;break;}
 }
 if(!it||!it.canChangeMediaPath())throw Error('找不到原素材');
 var span=[clip.start.ticks,clip.end.ticks,clip.inPoint.ticks,clip.outPoint.ticks].join('|');
 if(!p.save()||!File(p.path).copy('D:/传送门/tmp/time-machine-unlabel/before.prproj'))throw Error('未能备份');
 it.changeMediaPath(f.fsName,true);
 if(it.getMediaPath()!==f.fsName||[clip.start.ticks,clip.end.ticks,clip.inPoint.ticks,clip.outPoint.ticks].join('|')!==span){it.changeMediaPath(old.fsName,true);throw Error('片段核对失败');}
 if(!p.save())throw Error('未能保存');
 var T=Number(s.timebase),pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),one=new Time(),t=new Time();one.ticks=String(T);t.ticks=String(Number(clip.start.ticks)-Number(clip.inPoint.ticks)+1184*T);
 q.exportFramePNG(t.getFormatted(one,108),File('D:/传送门/tmp/time-machine-unlabel/pr.png').fsName);s.setPlayerPosition(pos);
 return 'relinked|'+span+'|'+it.getMediaPath();
})()
