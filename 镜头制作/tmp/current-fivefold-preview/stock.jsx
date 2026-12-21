(function(){
 var seq=app.project.activeSequence,dir='D:/传送门/tmp/current-fivefold-preview/',i=seq.getInPoint(),o=seq.getOutPoint();
 if(seq.name!=='传送门')throw Error('sequence');
 var note=[];
 try{
  seq.setInPoint(29765/60);seq.setOutPoint(29825/60);
  note.push(seq.getInPoint(),seq.getOutPoint());note.push(seq.exportAsMediaDirect(File(dir+'short-stock.mp4').fsName,File('D:/Adobe/Adobe Premiere Pro 2022/MediaIO/systempresets/4E49434B_48323634/00 - Match Source - High bitrate.epr').fsName,1));
 }finally{seq.setInPoint(i);seq.setOutPoint(o);}
 return note.toString();
})()


