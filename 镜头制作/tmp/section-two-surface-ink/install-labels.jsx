(function(){
var p=app.project,s=p.activeSequence,T=4233600000,root=p.rootItem,folder='D:/传送门/tmp/section-two-surface-ink/';
function read(n){var f=File(folder+n+'.json');f.encoding='UTF-8';f.open('r');var x=JSON.parse(f.read());f.close();return x;}
var old=read('old-labels'),plan=read('new-labels'),tr=s.videoTracks[1],files=[],all=[],bin=null;
if(s.name!=='传送门'||s.timebase!=T||old.length!==plan.length||tr.clips.numItems!==old.length)throw Error('序列或侧标轨不符');
for(var j=0;j<root.children.numItems;j++)if(root.children[j].name==='v3.3 场景参数')bin=root.children[j];
if(!bin)throw Error('bin');
for(var j=0;j<plan.length;j++){var a=plan[j],c=tr.clips[j],f=File(a.path);if(c.start.ticks/T!==a.a||c.end.ticks/T!==a.b||File(c.projectItem.getMediaPath()).fsName!==File(old[j].path).fsName||!f.exists)throw Error('预检查 '+j);if(!root.findItemsMatchingMediaPath(f.fsName,1).length)files.push(f.fsName);}
p.save();if(!File(p.path).copy(folder+'before-'+Date.now()+'.prproj'))throw Error('备份失败');
if(files.length&&!p.importFiles(files,true,bin,false))throw Error('导入失败');
for(j=0;j<plan.length;j++){a=plan[j];var matches=root.findItemsMatchingMediaPath(File(a.path).fsName,1);if(matches.length!==1)throw Error('匹配 '+j);var m=matches[0];if(a.b-a.a===1){var t=new Time();t.ticks=String(Number(m.getInPoint(1).ticks)+T);m.setOutPoint(t.seconds,1);}if(Math.abs((m.getOutPoint(1).ticks-m.getInPoint(1).ticks)/T-(a.b-a.a))>.01)throw Error('长度 '+j);all.push(m);}
for(j=0;j<plan.length;j++){a=plan[j];tr.clips[j].remove(false,false);tr.overwriteClip(all[j],String(a.a*T));c=tr.clips[j];if(c.start.ticks/T!==a.a||c.end.ticks/T!==a.b||c.projectItem.nodeId!==all[j].nodeId)throw Error('替换 '+j);var b=a.box,ps=c.components[1].properties;ps[0].setValue([(b[0]+b[2]/2)/1920,(b[1]+b[3]/2)/1080],false);ps[1].setValue(100,false);}
p.save();return j+' labels installed';
})()
