(function(){
 var p=app.project,s=p.activeSequence;
 var f=File('D:/传送门/剪辑/传送门.prproj'),dst=File('D:/传送门/tmp/chapter-six-a-frequency/before.prproj');
 if(!s||p.path!==f.fsName||s.name!=='传送门'||Number(s.timebase)!==4233600000)throw Error('活动工程不符');
 if(dst.exists)throw Error('备份已存在');
 var ok=p.save();if((ok!==0&&ok!==true)||!f.copy(dst.fsName))throw Error('保存备份失败');
 return 'Snapshot saved';
})();

