(function(){
var p=app.project,s=p.activeSequence,T=4233600000,root=File('D:/传送门/剪辑/传送门.prproj'),mfile=File('D:/传送门/剪辑/视频/片名_四行硬切入场_组间一秒.mov'),D='C:/Users/bcy00/AppData/Local/Temp/portal-title-pause-20261203/';
if(p.path!==root.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||!mfile.exists)throw Error('项目或素材不符');
function pos(fr){var q=new Time();q.ticks=String(fr*T);return q;}
function at(tr,fr){for(var j=0;j<tr.clips.numItems;j++){var c=tr.clips[j];if(Number(c.start.ticks)===fr*T)return c;}return null;}
function fs(c){return c&&c.projectItem.getMediaPath();}
function save(){var ok=p.save();if(ok!==true&&ok!==0)throw Error('保存失败');}
var v1=s.videoTracks[0],v2=s.videoTracks[1],title=at(v2,3176),bg=at(v1,3236),chapter=at(v2,3436);
if(!title||Number(title.end.ticks)!==3436*T||!bg||!chapter||fs(title)!==File('D:/传送门/剪辑/视频/片名_撞镜居中与右上移位_四行依次出现.mov').fsName)throw Error('切点已变化');
var bgpath=fs(bg),chapterpath=fs(chapter);
if(File(D+'live-before.prproj').exists||!root.copy(D+'disk-before.prproj'))throw Error('备份冲突');
save();if(!root.copy(D+'live-before.prproj'))throw Error('保存工作区失败');
var items=p.rootItem.findItemsMatchingMediaPath(mfile.fsName,1);
if(!items.length){p.importFiles([mfile.fsName],true,p.rootItem,false);items=p.rootItem.findItemsMatchingMediaPath(mfile.fsName,1);}
if(!items.length)throw Error('导入失败');
var item=items[0];if(Number(item.getOutPoint(1).ticks)!==304*T||Number(item.getInPoint(1).ticks)!==0)throw Error('片名源时长不符');
item.setOutPoint(pos(44).seconds,1);
if(Number(item.getOutPoint(1).ticks)!==44*T)throw Error('片名裁切出点不符');
s.insertClip(item,pos(3176),1,0);
if(fs(at(v2,3176))!==mfile.fsName||fs(at(v2,3220))!==File('D:/传送门/剪辑/视频/片名_撞镜居中与右上移位_四行依次出现.mov').fsName)throw Error('原片名插入后位置异常');
item.setOutPoint(pos(304).seconds,1);
if(Number(item.getOutPoint(1).ticks)!==T*304)throw Error('片名完整出点不符');
v2.overwriteClip(item,String(3176*T));
if(fs(at(v2,3176))!==mfile.fsName||Number(at(v2,3176).end.ticks)!==3480*T||fs(at(v2,3480))!==chapterpath)throw Error('新片名和章节衔接异常');
s.setPlayerPosition(String(3150*T));
save();return 'TITLE SAVED '+at(v2,3480).name;
})();

