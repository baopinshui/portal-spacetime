(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,out=[];
 for(var v=0;v<s.videoTracks.numTracks;v++){
    var tr=s.videoTracks[v];
    for(var i=0;i<tr.clips.numItems;i++){
        var c=tr.clips[i];if(c.start.ticks/T>=90098||c.end.ticks/T<=89195)continue;
        out.push([v,c.name,c.start.ticks/T,c.end.ticks/T]);
        if(v!==1)continue;
        out.push(['source',c.inPoint.ticks/T,c.outPoint.ticks/T,c.projectItem.getMediaPath()]);
        for(var j=0;j<c.components.numItems;j++){
            var fx=c.components[j],r=[fx.matchName];for(var l=0;l<fx.properties.numItems;l++){
                var f=fx.properties[l];try{r.push(f.isTimeVarying()?'anim '+f.getKeys().length:String(f.getValue()));}catch(e){r.push('?');}
            }out.push(r);
        }
    }
 }
 return out.join(' / ');
})();
