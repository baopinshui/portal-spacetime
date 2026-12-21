(function(){
 var s=app.project.activeSequence;
 if(!s || s.name!='传送门' || app.project.path!=File('D:/传送门/剪辑/传送门.prproj').fsName || Number(s.timebase)!=4233600000)throw Error('sequence mismatch');
 var entry=Number(s.getInPoint()),exit=Number(s.getOutPoint());
 try{
 s.setInPoint(115996/60);s.setOutPoint(116971/60);
 if(Math.abs(s.getInPoint()*60-115996)>.01 || Math.abs(s.getOutPoint()*60-116971)>.01)throw Error('range mismatch');
 return s.exportAsMediaDirect(File("D:/传送门/tmp/chapter-seven-rigid-desk/sequence-style-review.mp4").fsName,File("C:/Users/bcy00/AppData/Local/Temp/portal_fivefold_export/chapter-transition-reel.epr").fsName,1);
 }finally{s.setInPoint(entry);s.setOutPoint(exit);}
 })()