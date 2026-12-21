(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-title/';
if (p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('项目或序列不符');
var ret=p.save();if(ret!==0&&ret!==true)throw Error('保存失败');
var shots=[],step=new Time();step.ticks=String(T);
for(var v=0;v<s.videoTracks.numTracks;v++){var cs=s.videoTracks[v].clips;for(var j=0;j<cs.numItems;j++){
var c=cs[j];shots.push([v,Math.round(Number(c.start.ticks)/T),Math.round(Number(c.end.ticks)/T),c.name,Math.round(Number(c.inPoint.ticks)/T),c.projectItem.getMediaPath(),!!c.disabled]);
}}
var out=File(dir+'live.json');out.encoding='UTF8';out.open('w');var records=[];for(var i=0;i<shots.length;i++){var fields=[];for(var k=0;k<shots[i].length;k++){var x=shots[i][k];fields.push(typeof x==='string'?'"'+x.replace(/\\/g,'/').replace(/"/g,'\\"')+'"':String(x));}records.push('['+fields.join(',')+']');}out.write('['+records.join(',')+']');out.close();
app.enableQE();var q=qe.project.getActiveSequence();
for(var i=0,frames=[122742,123641,73014];i<frames.length;i++){var t=new Time();t.ticks=String(frames[i]*T);q.exportFramePNG(t.getFormatted(step,108),File(dir+'ref-'+frames[i]+'.png').fsName);}
return shots.length+' timeline video items';
})();
