(function(){
 var s=app.project.activeSequence,oldIn=Number(s.getInPoint()),oldOut=Number(s.getOutPoint());
 if(!s||s.name!=='传送门'||s.timebase!=4233600000)throw Error('序列不符');
 try{
  s.setInPoint(108000/60);s.setOutPoint(112166/60);
  if(Math.abs(Number(s.getInPoint())*60-108000)>.01 || Math.abs(Number(s.getOutPoint())*60-112166)>.01)throw Error('出入点不符');
  return s.exportAsMediaDirect(File("D:/传送门/tmp/current-fivefold-preview/rendering.mp4").fsName,File("C:/Users/bcy00/AppData/Local/Temp/portal_fivefold_export/fast.epr").fsName,1);
 }finally{s.setInPoint(oldIn);s.setOutPoint(oldOut);}
 })()