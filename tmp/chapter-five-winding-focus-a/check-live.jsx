(function(){
    var s=app.project.activeSequence,T=4233600000,v1=s.videoTracks[0];
    for(var j=0;j<v1.clips.numItems;j++){
        var c=v1.clips[j];
        if(Number(c.start.ticks)/T!==67194)continue;
        var found=false;
        for(var i=0;i<c.components.numItems;i++){
            var comp=c.components[i];
            if(comp.matchName!=='AE.ADBE Motion')continue;
            for(var k=0;k<comp.properties.numItems;k++){
                var prop=comp.properties[k];
                if(!/^(Scale|缩放|比例)$/.test(prop.displayName))continue;
                if(Number(prop.getValue())!==100||prop.isTimeVarying())throw Error('PR 运动缩放参数异常');
                found=true;
            }
        }
        if(!found)throw Error('无法识别 PR 运动缩放参数');
        return c.projectItem.getMediaPath()+' | Scale 100 | position '+Number(s.getPlayerPosition().ticks)/T;
    }
    throw Error('未找到目标片段');
})();
