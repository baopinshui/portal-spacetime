(function(){
 var p=app.project,s=p.activeSequence;if(p.path!=File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!="传送门")throw Error("wrong project");
 var T=Number(s.timebase);app.enableQE();var q=qe.project.getActiveSequence();
 function tm(n){var t=new Time();t.ticks=String(n*T);return t;}
 var frames=[9786,2810,1040];for(var i=0;i<frames.length;i++){var n=frames[i];q.exportFramePNG(tm(n).getFormatted(tm(1),108),File("D:/传送门/tmp/caption-font/AFTER"+n+".png").fsName);}
 return s.getPlayerPosition().ticks;
})();

