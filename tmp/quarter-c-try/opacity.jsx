(function(){
var s=app.project.activeSequence,T=Number(s.timebase),tr=s.videoTracks[1],r=[];
for(var i=0;i<tr.clips.numItems;i++){var c=tr.clips[i];if(c.start.ticks/T===34600){
 for(var j=0;j<c.components.numItems;j++){var fx=c.components[j];if(fx.matchName!=='AE.ADBE Opacity')continue;
 var v=fx.properties[0];for(var k=0;k<3;k++){var t=new Time();t.ticks=String([0,8,17][k]*T);r.push(v.getValueAtTime(t));}
 }}}
return r.join(',');
})()
