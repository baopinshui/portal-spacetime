(function(){
 var p=app.project,s=p.activeSequence,T=4233600000;
 if(!s||s.name!=='传送门'||s.timebase/T!==1)throw Error('序列不符');
 var list=[];
 for(var v=0;v<s.videoTracks.numTracks;v++){
  var tr=s.videoTracks[v],cs=tr.clips;
  for(var j=0;j<cs.numItems;j++){
   var c=cs[j],effects=[];
   for(var k=0;k<c.components.numItems;k++){
    var comp=c.components[k],props=[];
    for(var i=0;i<comp.properties.numItems;i++){
     var pr=comp.properties[i],keys=null,val=null;
     try{if(pr.isTimeVarying()){keys=[];var kk=pr.getKeys();for(var h=0;kk&&h<kk.length;h++)keys.push([Number(kk[h].ticks)/T,pr.getValueAtTime(kk[h])]);}else val=pr.getValue();}catch(e){}
     props.push([pr.displayName,val,keys]);
    }
    effects.push([comp.matchName,props]);
   }
   list.push({v:v,a:c.start.ticks/T,b:c.end.ticks/T,ip:c.inPoint.ticks/T,op:c.outPoint.ticks/T,name:c.name,path:c.projectItem.getMediaPath(),effects:effects,enabled:!c.disabled});
  }
 }
 var out=File('D:/传送门/tmp/chapter-seven-plane-impact/after-density.json');out.encoding='UTF-8';out.open('w');out.write(JSON.stringify({tracks:s.videoTracks.numTracks,list:list}));out.close();return list.length;
})()




