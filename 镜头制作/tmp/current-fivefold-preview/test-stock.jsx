(function(){
 var seq=app.project.activeSequence,dir='D:/传送门/tmp/current-fivefold-preview/',i=seq.getInPoint(),o=seq.getOutPoint();
 if(seq.name!=='传送门')throw Error('sequence');
 var note=[];
 try{
  seq.setInPoint(29765/60);seq.setOutPoint(29825/60);
  note.push(seq.exportAsMediaDirect(File(dir+'test-stock.mp4').fsName,File('C:/Users/bcy00/AppData/Local/Temp/portal_fivefold_export/stock.epr').fsName,1));
 }finally{seq.setInPoint(i);seq.setOutPoint(o);}
 return note.toString();
})()

