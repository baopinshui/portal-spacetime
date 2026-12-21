(function(){
var p=app.project,s=p.activeSequence,T=4233600000,msg=[];
for(var j=0;j<3;j++){
 var n=[345,422,426][j],c=s.videoTracks[0].clips[n];
 var txt=[n,c.name,c.start.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T];
 for(var i=0;i<c.components.numItems;i++){
   var m=c.components[i];txt.push(m.matchName);
   for(var h=0;h<m.properties.numItems;h++){
     var u=m.properties[h],label=u.displayName;
     try {
       if(u.isTimeVarying()){
         var keys=u.getKeys(),inside=[];
         for(var k=0;k<keys.length;k++){
           if(Number(keys[k].ticks)>=Number(c.inPoint.ticks)&&Number(keys[k].ticks)<Number(c.outPoint.ticks))inside.push(keys[k].ticks/T+'='+u.getValueAtKey(keys[k]));
         }
         txt.push(label+' n='+keys.length+' in '+u.getValueAtTime(c.inPoint)+' out '+u.getValueAtTime(c.outPoint)+' keys '+inside.join(','));
       }else txt.push(label+' '+u.getValue());
     }catch(err){}
   }
 }
 msg.push(txt.join(' / '));
}
return msg.join('\n');
})()
