(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-eight-weyl-flat/';
 if(!s||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||Number(s.timebase)!==T||s.end/T!==168503)throw Error('检查主序列');
 var first=133293,tail=134317,oldIn=Number(s.getInPoint()),oldOut=Number(s.getOutPoint()),pos=s.getPlayerPosition().ticks;
 var preset=File('C:/Users/bcy00/AppData/Local/Temp/portal_fivefold_export/chapter-transition-reel.epr'),dest=File(dir+'review-range.mp4');
 if(!preset.exists||dest.exists)throw Error('检查导出预设或文件名');
 var r;
 try{
   s.setInPoint(first/60+0.000001); s.setOutPoint(tail/60+0.000001);
   if(Math.abs(s.getInPoint()*60-first)>.01||Math.abs(s.getOutPoint()*60-tail)>.01)throw Error('range changed');
   r=s.exportAsMediaDirect(dest.fsName,preset.fsName,1);
 } finally {
   s.setInPoint(oldIn);s.setOutPoint(oldOut);s.setPlayerPosition(pos);
 }
 if(Math.abs(s.getInPoint()-oldIn)>1e-7||Math.abs(s.getOutPoint()-oldOut)>1e-7||s.getPlayerPosition().ticks!==pos)throw Error('标记需复核');
 return [r,first,tail,oldIn,oldOut,pos/T].join(' ');
})()
