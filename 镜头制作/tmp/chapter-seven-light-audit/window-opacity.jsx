(function(){
 var s=app.project.activeSequence,T=Number(s.timebase),cs=s.videoTracks[2].clips,o=[];
 function time(i){var t=new Time();t.ticks=String(i*T);return t}
 for(var i=0;i<cs.numItems;i++){var c=cs[i];if(c.start.ticks/T!==111663)continue;
 for(var j=0;j<c.components.numItems;j++){var fx=c.components[j];if(fx.matchName!=='AE.ADBE Opacity')continue;var p=fx.properties[0],ks=p.getKeys();for(var k=0;ks&&k<ks.length;k++)o.push([ks[k].ticks/T,p.getValueAtTime(ks[k])]);var first=-1,last=-1;for(k=0;k<503;k++){if(p.getValueAtTime(time(k))>0){if(first===-1)first=k;last=k;}}o.push([first,last]);}}
 return JSON.stringify(o);
})()
