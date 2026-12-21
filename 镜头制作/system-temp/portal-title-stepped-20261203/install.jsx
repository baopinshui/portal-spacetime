(function(){var T=4233600000,p=app.project,s=p.activeSequence;
if(!p||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('工程或序列不符');
var track=s.videoTracks[1],item=null;
for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];if(Number(c.start.ticks)===3176*T && Number(c.end.ticks)===3436*T){item=c;break;}}
if(!item)throw Error('片名剪辑点已改变');
function proof(frame,file){var one=new Time(),pos=new Time();one.ticks=String(T);pos.ticks=String(T*frame);app.enableQE();qe.project.getActiveSequence().exportFramePNG(pos.getFormatted(one,108),File(file).fsName);}

var old=File('D:/传送门/剪辑/视频/片名_撞镜居中与右上移位.mov');
var fresh=File('D:/传送门/剪辑/视频/片名_撞镜居中与右上移位_四行依次出现.mov');
var media=item.projectItem;
if(!fresh.exists||media.getMediaPath()!==old.fsName||!media.canChangeMediaPath())throw Error('原片名或新素材不符');
function times(c){return [c.start.ticks,c.end.ticks,c.inPoint.ticks,c.outPoint.ticks].join('/');}
function save(){var a=p.save();if(a!==true&&a!==0)throw Error('工程保存失败');}
var orig=times(item),pos=s.getPlayerPosition().ticks,q=File(p.path);
save();if(!q.copy('C:/Users/bcy00/AppData/Local/Temp/portal-title-stepped-20261203/live-before.prproj'))throw Error('当前工程备份失败');
try{
 media.changeMediaPath(fresh.fsName,true);
 if(media.getMediaPath()!==fresh.fsName||times(item)!==orig||Number(media.getOutPoint(1).ticks)!==260*T)throw Error('重链接校验失败');
 save();
}catch(e){media.changeMediaPath(old.fsName,true);save();throw e;}
var frames=[3176,3177,3178,3193,3194,3195,3196,3277];
for(var j=0;j<frames.length;j++)proof(frames[j],'C:/Users/bcy00/AppData/Local/Temp/portal-title-stepped-20261203/after-'+frames[j]+'.png');
s.setPlayerPosition(String(T*3150));return 'UPDATED '+media.getMediaPath()+' | '+times(item)+' | '+s.getPlayerPosition().ticks;
})();
