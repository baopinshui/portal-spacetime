(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,F=File('D:/传送门/剪辑/传送门.prproj'),dir='D:/传送门/tmp/observer-strip-context/';
 if(p.path!=F.fsName||!s||s.sequenceID!='b64c73d5-73f6-4c42-97aa-36a63c7139d1')throw Error('project or sequence changed');
 var f=File(dir+'plan.json');f.encoding='UTF-8';if(!f.open('r'))throw Error('no plan');
 var rows=eval('('+f.read()+')');f.close();
 var work=[],bak=File(dir+'before-live.prproj');
 for(var i=0;i<rows.length;i++){
  var r=rows[i],cs=s.videoTracks[r[0]].clips,match=null,old=File(r[3]),fresh=File(r[4]);
  for(var j=0;j<cs.numItems;j++){
   var c=cs[j];
   if(c.start.ticks/T==r[1] && c.end.ticks/T==r[2] && c.inPoint.ticks/T==0 && c.outPoint.ticks/T==r[2]-r[1] && c.projectItem.getMediaPath()==old.fsName)match=c;
  }
  if(!old.exists||!fresh.exists||!match||!match.projectItem.canChangeMediaPath())throw Error('preflight '+i);
  work.push([match.projectItem,old.fsName,fresh.fsName,match]);
 }
 function save(){var status=p.save();if(status!==0&&status!==true)throw Error("save "+status);}
 if(bak.exists)throw Error('backup exists');save();
 if(!F.copy(bak.fsName)||!bak.exists||bak.length!=F.length)throw Error('backup failed');
 var changed=[];
 try{
  for(i=0;i<work.length;i++){
   var a=work[i];a[0].changeMediaPath(a[2],true);
   if(a[0].getMediaPath()!=a[2])throw Error('relink '+i);
   changed.push(a);
   if(a[3].start.ticks/T!=rows[i][1]||a[3].end.ticks/T!=rows[i][2])throw Error('edit changed '+i);
  }
  save();return 'saved '+changed.length+' clips';
 }catch(e){for(i=changed.length-1;i>=0;i--)changed[i][0].changeMediaPath(changed[i][1],true);save();throw e;}
})();
