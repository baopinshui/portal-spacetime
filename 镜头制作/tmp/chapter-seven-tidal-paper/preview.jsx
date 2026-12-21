(function(){
 var s=app.project.activeSequence;
 if(!s || s.name!='传送门' || app.project.path!=File('D:/传送门/剪辑/传送门.prproj').fsName || Number(s.timebase)!=4233600000)throw Error('sequence mismatch');
 var entry=Number(s.getInPoint()),exit=Number(s.getOutPoint());
 try{
 s.setInPoint(120455/60);s.setOutPoint(121289/60);
 if(Math.abs(s.getInPoint()*60-120455)>.01 || Math.abs(s.getOutPoint()*60-121289)>.01)throw Error('range mismatch');
 return s.exportAsMediaDirect(File("D:/传送门/tmp/chapter-seven-tidal-paper/premiere-speed-form.mp4").fsName,File("C:/Users/bcy00/AppData/Local/Temp/portal_fivefold_export/chapter-transition-reel.epr").fsName,1);
 }finally{s.setInPoint(entry);s.setOutPoint(exit);}
 })()

