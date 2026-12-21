(function(){var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();function tm(n){var t=new Time();t.ticks=String(Math.round(n*T));return t;}
try{var v=s.videoTracks[0];for(var i=0;i<v.clips.numItems;i++){var c=v.clips[i],p=c.projectItem;if(p.getMediaPath().indexOf("v3.3默认场景_三分之一速环绕.mp4")>=0){var path=File("D:/传送门/剪辑/视频/v3.3默认场景_半距慢速环绕.mp4").fsName;p.changeMediaPath(path,true);if(p.getMediaPath()!=path)return p.getMediaPath();return [c.start.ticks/T,c.end.ticks/T,app.project.save()].join("|");}}return "missing";}catch(e){return String(e);}
})();


