(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/section-two-surface-ink/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('项目变化');
var f=File(dir+'triangle-jobs.json');f.encoding='UTF-8';f.open('r');var rows=JSON.parse(f.read());f.close();
var hits={};for(var v=0;v<s.videoTracks.numTracks;v++){var tr=s.videoTracks[v];for(var k=0;k<tr.clips.numItems;k++){var path=tr.clips[k].projectItem.getMediaPath();hits[path]=(hits[path]||0)+1;}}
for(var i=0;i<rows.length;i++){var j=rows[i],c=s.videoTracks[0].clips[j.i],old=File(j.path).fsName,newf=File(j.new);if(!c||c.start.ticks/T!==j.a||c.end.ticks/T!==j.b||c.inPoint.ticks/T!==0||c.outPoint.ticks/T!==j.b-j.a||c.projectItem.getMediaPath()!==old||hits[old]!==1||!c.projectItem.canChangeMediaPath()||!newf.exists)throw Error('核对失败 '+j.i);}
for(i=0;i<rows.length;i++){j=rows[i];c=s.videoTracks[0].clips[j.i];newf=File(j.new);c.projectItem.changeMediaPath(newf.fsName,true);if(c.projectItem.getMediaPath()!==newf.fsName||c.start.ticks/T!==j.a||c.end.ticks/T!==j.b||c.outPoint.ticks/T!==j.b-j.a)throw Error('重新链接失败 '+j.i);}
p.save();return rows.length+' second chapter sources replaced';
})()
