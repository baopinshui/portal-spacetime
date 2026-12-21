(function(){
var p=app.project,s=p.activeSequence,T=4233600000;
if(!s||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('check sequence');
var time=s.getPlayerPosition(),n=Number(time.ticks)/T,fr=new Time();fr.ticks=String(T);
var out=[time.getFormatted(fr,108),n,s.end/T];
for(var j=0;j<2;j++){
 var clips=s.videoTracks[j].clips;
 for(var i=0;i<clips.numItems;i++){
 var c=clips[i],a=c.start.ticks/T,b=c.end.ticks/T;
 if(a<=n&&b>n)out.push([j+1,c.name,a,b,n-a]);
 }}
return out.join('\n');
})()
