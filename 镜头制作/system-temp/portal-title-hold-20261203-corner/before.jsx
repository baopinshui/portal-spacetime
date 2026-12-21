(function(){var T=4233600000,p=app.project,s=p.activeSequence;
if(!p||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('工程或序列不符');
var track=s.videoTracks[1],item=null;
for(var i=0;i<track.clips.numItems;i++){var c=track.clips[i];if(Number(c.start.ticks)===3176*T && Number(c.end.ticks)===3436*T){item=c;break;}}
if(!item)throw Error('片名剪辑点已改变');
function proof(frame,file){var one=new Time(),pos=new Time();one.ticks=String(T);pos.ticks=String(T*frame);app.enableQE();qe.project.getActiveSequence().exportFramePNG(pos.getFormatted(one,108),File(file).fsName);}
var prev=s.getPlayerPosition().ticks;proof(3251,'C:/Users/bcy00/AppData/Local/Temp/portal-title-hold-20261203-corner/before-3251.png');s.setPlayerPosition(prev);return item.projectItem.getMediaPath()+' | '+prev;})()
