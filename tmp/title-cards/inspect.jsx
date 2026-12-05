(function(){try{var s=app.project.activeSequence,T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();function tm(n){var t=new Time();t.ticks=String(Math.round(n*T));return t;}
var a=[];for(var i=0;i<s.videoTracks.numTracks;i++){var v=s.videoTracks[i];for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.end.ticks/T>3000&&c.start.ticks/T<3700)a.push([i,c.start.ticks/T,c.end.ticks/T,c.name,c.inPoint.ticks/T,c.getSpeed()]);}}a.push(s.exportAsProject(File("D:/传送门/tmp/title-cards/state.prproj").fsName));return a.join("|");
}catch(e){return String(e);}})();
