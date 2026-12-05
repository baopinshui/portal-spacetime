(function(){var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();function tm(n){var t=new Time();t.ticks=String(Math.round(n*T));return t;}
try{var v=s.videoTracks[0];for(var i=0;i<v.clips.numItems;i++){var c=v.clips[i],p=c.projectItem;if(p.getMediaPath().indexOf("第一节_降镜与缓绕桌面.mp4")>=0){var path=File("D:/传送门/剪辑/视频/第一节_桌面俯视下降至近景.mp4").fsName;p.changeMediaPath(path,true);if(p.getMediaPath()!=path)return p.getMediaPath();return [c.start.ticks/T,c.end.ticks/T,app.project.save()].join("|");}}return "missing";}catch(e){return String(e);}
})();




