(function(){
 var p=app.project,s=p.activeSequence,T=4233600000;
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门')throw Error('wrong project');
 app.enableQE();var q=qe.project.getActiveSequence(),step=new Time();step.ticks=String(T);
 var pos=s.getPlayerPosition().ticks,frames=[73048,73058,73068,73490,74050,74528];
 try{
  for(var j=0;j<frames.length;j++){
   var t=new Time();t.ticks=String(frames[j]*T);
   q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-five-acceleration/before-proof-'+frames[j]+'.png').fsName);
  }
 }finally{s.setPlayerPosition(pos);}
 return 'PROOF '+frames.length;
})();
