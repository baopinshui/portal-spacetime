(function(){
    var s=app.project.activeSequence,T=4233600000,lines=[];
    for(var v=0;v<2;v++){
        var list=s.videoTracks[v].clips;
        for(var i=0;i<list.numItems;i++){
            var c=list[i],a=c.start.ticks/T,b=c.end.ticks/T;
            if(a!==87094&&!(c.name.indexOf('貌似的结论')>=0||c.name.indexOf('引用时的虚化')>=0))continue;
            lines.push([v,c.name,a,b,c.inPoint.ticks/T]);
            for(var j=0;j<c.components.numItems;j++){
                var fx=c.components[j],p=fx.properties[0];
                if(fx.matchName==='AE.ADBE Motion')lines.push('motion '+p.getValue()+' '+fx.properties[1].getValue());
                else if(fx.matchName==='AE.ADBE Opacity'||fx.matchName==='AE.ADBE Gaussian Blur 2'){
                    var kk=p.getKeys(),str=[];if(kk)for(var k=0;k<kk.length;k++)str.push((kk[k].ticks/T)+'='+p.getValueAtTime(kk[k]));lines.push(fx.matchName+' '+str);
                }
            }
        }
    }
    return lines.join('\n');
})()
