(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/剪辑/视频/',pr=File('D:/传送门/剪辑/传送门.prproj');
 var old=File(dir+'第四节_场景四散重组与类空共速.mp4'),f=File(dir+'第四节_水平散开汇聚与类空共速.mp4');
 if(p.path!==pr.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||!f.exists)throw Error('工程或素材不符');
 var clips=s.videoTracks[0].clips,it=null,match=null,n=0;
 for(var i=0;i<clips.numItems;i++){var c=clips[i];if(c.projectItem.getMediaPath()===old.fsName){n++;match=c;it=c.projectItem;}}
 if(n!==1||!it.canChangeMediaPath()||Number(match.start.ticks)/T!==56097||Number(match.end.ticks)/T!==57277||Number(match.inPoint.ticks)!==0)throw Error('目标片段已变化');
 var times=[match.start.ticks,match.end.ticks,match.inPoint.ticks,match.outPoint.ticks].join('|');
 if(!p.save()||!pr.copy('D:/传送门/tmp/spacelike-camera-time/before.prproj'))throw Error('备份失败');
 it.changeMediaPath(f.fsName,true);
 if(it.getMediaPath()!==f.fsName||[match.start.ticks,match.end.ticks,match.inPoint.ticks,match.outPoint.ticks].join('|')!==times){it.changeMediaPath(old.fsName,true);throw Error('重链接检查失败');}
 if(!p.save())throw Error('保存失败');
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),one=new Time();one.ticks=String(T);
 for(var j=0;j<6;j++){var t=new Time();t.ticks=String((56097+[189,263,450,1012,1072,1172][j])*T);q.exportFramePNG(t.getFormatted(one,108),File('D:/传送门/tmp/spacelike-camera-time/pr'+j+'.png').fsName);}
 s.setPlayerPosition(pos);return 'saved '+times;
})()
