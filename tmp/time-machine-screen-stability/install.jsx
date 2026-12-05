(function(){
 var p=app.project,s=p.activeSequence,dir='D:/传送门/剪辑/视频/',T=4233600000;
 if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('序列不符');
 var specs=[['第四节_时间机器_侧后归位柔和减速','第四节_时间机器_侧后归位表盘稳定',53452,55659],['第四节_时间机器_侧后收尾连续减速','第四节_时间机器_侧后接续表盘稳定',55659,56097]],matches=[];
 for(var n=0;n<2;n++){
 var r=specs[n],old=File(dir+r[0]+'.mp4'),target=File(dir+r[1]+'.mp4'),found=null;
 for(var i=0;i<s.videoTracks[0].clips.numItems;i++){var c=s.videoTracks[0].clips[i];if(c.projectItem.getMediaPath()===old.fsName&&Number(c.start.ticks)===r[2]*T&&Number(c.end.ticks)===r[3]*T&&Number(c.inPoint.ticks)===0)found=c;}
 if(!found||!found.projectItem.canChangeMediaPath()||!target.exists)throw Error('素材或剪辑点已变化 '+old.fsName);
 matches.push({c:found,it:found.projectItem,old:old,target:target});
 }
 if(!p.save()||!File(p.path).copy('D:/传送门/tmp/time-machine-screen-stability/before.prproj'))throw Error('备份失败');
 try {for(var n=0;n<2;n++){var m=matches[n];m.it.changeMediaPath(m.target.fsName,true);
 if(m.it.getMediaPath()!==m.target.fsName||Number(m.c.start.ticks)/T!==specs[n][2]||Number(m.c.end.ticks)/T!==specs[n][3])throw Error('重新链接失败');}
 if(!p.save())throw Error('保存失败');}
 catch(e){for(var i=0;i<2;i++){var m=matches[i];if(m.it.getMediaPath()===m.target.fsName)m.it.changeMediaPath(m.old.fsName,true);}p.save();throw e;}
 var pos=s.getPlayerPosition().ticks;app.enableQE();var q=qe.project.getActiveSequence(),one=new Time();one.ticks=String(T);
 for(var i=0;i<4;i++){var t=new Time();t.ticks=String((53452+[2193,2207,2211,2224][i])*T);q.exportFramePNG(t.getFormatted(one,108),File('D:/传送门/tmp/time-machine-screen-stability/cue'+i+'.png').fsName);}
 s.setPlayerPosition(pos);return 'relinked both';
})()
