(function(){var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/film-parameter-overlay/';
var proj=File('D:/传送门/剪辑/传送门.prproj');if(p.path!==proj.fsName||s.name!=='传送门'||+s.timebase!==T)throw Error('工程变化');
function save(){var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');}save();
var backup=File(dir+'before.prproj');if(!backup.exists&&!proj.copy(backup.fsName))throw Error('备份失败');
var n=s.videoTracks.numTracks,ac=s.audioTracks.numTracks,ct=[],i;
for(i=0;i<n;i++)ct.push(s.videoTracks[i].clips.numItems);
if(n!==5||ct.join(',')!=='266,40,5,3,3'){if(ct[0]!==266||n!==5)throw Error('轨道布局已改变 '+ct.join(','));}
app.enableQE();var q=qe.project.getActiveSequence();q.addTracks(1,1,0);
var cc=[];for(i=0;i<s.videoTracks.numTracks;i++)cc.push(s.videoTracks[i].clips.numItems);
if(s.videoTracks.numTracks!==n+1||cc[0]!==ct[0]||cc[1]!==0||s.audioTracks.numTracks!==ac)throw Error('新轨位置错误 '+cc.join(',')+' audio '+ac+' to '+s.audioTracks.numTracks);
for(i=1;i<n;i++)if(cc[i+1]!==ct[i])throw Error('原有轨道被改变');
s.videoTracks[1].name='v3.3 场景参数';save();return 'video '+cc.join(',')+' audio '+ac;})()
