(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0],r=[];
 for(var i=0;i<v.clips.numItems;i++){var c=v.clips[i];if(c.start.ticks/T>=13715&&c.end.ticks/T<=14846){
 r.push(c.name+" "+c.start.ticks/T+".."+c.end.ticks/T);
 for(var j=0;j<c.components.numItems;j++){var m=c.components[j];var a=[];for(var k=0;k<m.properties.numItems;k++){var q=m.properties[k];try{a.push(q.displayName+"="+q.getValue()+"/"+q.isTimeVarying());}catch(e){}}r.push(m.displayName+" "+a.join(","));}}}return r.join("\n");
})()
