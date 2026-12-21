(function(){
 var s=app.project.activeSequence;
 if(!s || s.name!='传送门' || app.project.path!=File('D:/传送门/剪辑/传送门.prproj').fsName || Number(s.timebase)!=4233600000)throw Error('sequence mismatch');
 var entry=Number(s.getInPoint()),exit=Number(s.getOutPoint());
 try{
 s.setInPoint(111663/60);s.setOutPoint(120519/60);
 if(Math.abs(s.getInPoint()*60-111663)>.01 || Math.abs(s.getOutPoint()*60-120519)>.01)throw Error('range mismatch');
 return s.exportAsMediaDirect(File("D:/传送门/视频输出/第七节_显示曲线修正版.mp4").fsName,File("C:/Users/bcy00/AppData/Local/Temp/portal_fivefold_export/chapter-transition-reel.epr").fsName,1);
 }finally{s.setInPoint(entry);s.setOutPoint(exit);}
 })()


