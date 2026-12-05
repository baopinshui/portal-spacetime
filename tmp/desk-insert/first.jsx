(function(){
 var f=File("D:/传送门/tmp/desk-insert/viewport.prproj");app.openDocument(f.fsName,true,true,true,true);
 if(app.project.path!=f.fsName)throw Error("temporary project not active");var s=app.project.activeSequence,T=Number(s.timebase),v=s.videoTracks[0],start=11512,end=11923,found=false;
 for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.start.ticks/T==start&&c.end.ticks/T==end&&c.getSpeed()>2.699&&c.projectItem.getMediaPath().indexOf("03.32.56.01")>=0)found=true;}
 if(!found)throw Error("missing edit");
 app.enableQE();var q=qe.project.getActiveSequence();
 function tm(n){var t=new Time();t.ticks=String(n*T);return t;}
 $.sleep(5500);for(var i=start;i<start+24;i++){q.exportFramePNG(tm(i).getFormatted(tm(1),108),File("D:/传送门/tmp/desk-insert/view"+i+".png").fsName);}
 return "requested 411";
})();

