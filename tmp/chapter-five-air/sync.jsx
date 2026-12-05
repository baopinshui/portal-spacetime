(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,pr=File('D:/传送门/剪辑/传送门.prproj');
 if(!p||p.path!==pr.fsName||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('活动工程不符');
 if(!pr.copy('D:/传送门/tmp/chapter-five-air/on-disk-before.prproj'))throw Error('备份失败');
 var result=p.save();if(result!==0&&result!==true)throw Error('保存失败');
 if(!pr.copy('D:/传送门/tmp/chapter-five-air/live-before.prproj'))throw Error('备份失败');
 return 'saved live project; playhead frame '+Number(s.getPlayerPosition().ticks)/T;
})();
