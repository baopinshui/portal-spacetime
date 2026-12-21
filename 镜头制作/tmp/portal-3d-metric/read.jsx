(function(){
var seq=app.project.activeSequence,T=Number(seq.timebase),out=[];if(seq.name!="传送门"||T!==4233600000)throw Error("wrong sequence");
for(var j=0;j<seq.videoTracks.numTracks;j++){var cs=seq.videoTracks[j].clips;for(var i=0;i<cs.numItems;i++){var c=cs[i],a=c.start.ticks/T,b=c.end.ticks/T;if(a<20100&&b>19000||a<26900&&b>26200)out.push([j,a,b,c.projectItem.getMediaPath()].join("|"));}}
return out.join("\n");
})();
