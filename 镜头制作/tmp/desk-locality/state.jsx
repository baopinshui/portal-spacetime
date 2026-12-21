(function(){
 var p=app.project,s=p.activeSequence,t=Number(s.timebase),list=[];
 for(var i=0;i<s.videoTracks.numTracks;i++){var v=s.videoTracks[i];for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.end.ticks/t>=10019&&c.start.ticks/t<10982)list.push([i,c.name,c.start.ticks/t,c.end.ticks/t]);}}return [p.path,s.name,t,list.join("|")].join(" / ");
})();



