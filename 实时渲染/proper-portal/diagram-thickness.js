  // Only the diagram fades: split-view dividers and the scene keep their opacity.
  // Keep its last regular geometry during fade-out; never evaluate a collapsed
  // a=h=0 embedding. The ordinary visible path still draws directly to ctx.
  let diagramThickness=null,lastRegularDiagram=null,diagramFadeLayer=null,diagramFadeTimer=0,diagramFadeKey='',diagramFadeLayout=null,diagramLiveKey='';
  function diagramThicknessOpacity(now){
    if(!diagramThickness)return params.a===0&&params.h===0?0:1;
    const u=C.clamp((now-diagramThickness.start)/500),ease=u*u*(3-2*u);
    return C.mix(diagramThickness.from,diagramThickness.to,ease);
  }
  function syncDiagramThickness(now){
    const to=params.a===0&&params.h===0?0:1;
    if(diagramThickness&&now<diagramThickness.start)diagramThickness=null;
    if(!diagramThickness){diagramThickness={from:to,to,start:now};return;}
    if(to!==diagramThickness.to){const from=diagramThicknessOpacity(now);diagramThickness={from,to,start:now};}
    if(!api.timeline&&diagramThickness.from!==to&&now-diagramThickness.start<500&&!diagramFadeTimer){
      diagramFadeTimer=setTimeout(()=>{diagramFadeTimer=0;api.live();},16);
    }
  }
  api.syncDiagramThickness=()=>{
    const to=params.a===0&&params.h===0?0:1;
    if(!api.timeline&&diagramThickness&&to!==diagramThickness.to)api.live();
  };
  function compose(diagram,local){
    const [W,H]=sizeCanvases(),now=api.timeline?api.time*1000:performance.now();syncDiagramThickness(now);
    const alpha=diagramThicknessOpacity(now),thin=params.a===0&&params.h===0;
    let current=lastRegularDiagram;
    if(!thin){
      const actual=D.marker(camera,geometry,diagram?.pair??settings.diagramPair,settings.rayMix??settings.rayMode);
      current={actual,s:D.state(diagram,local,actual,params),local};lastRegularDiagram=current;
    }
    // The live diagram depends on geometry and the camera marker, not on a
    // resting observer's clock. Reuse unchanged canvas pixels and hit layout.
    const liveKey=api.timeline?'':JSON.stringify([W,H,current?.s,current?.actual,alpha]);
    if(liveKey&&liveKey===diagramLiveKey)return current?.s||{expand:0,visible:false};
    diagramLiveKey=liveKey;ctx.clearRect(0,0,W,H);
    if(current&&alpha>0&&current.s.expand>0&&current.s.freezeBackground)ctx.drawImage(frozen,0,0,W,H);
    drawDividers(api.timeline?compiled[currentIndex]:null,local);
    activeLayout=null;
    if(current&&alpha>0&&diagram?.visible!==false){
      const {s,actual}=current;
      if(alpha===1)activeLayout=D.draw(ctx,W,H,s,actual,current.local);
      else{
        diagramFadeLayer??=document.createElement('canvas');
        if(diagramFadeLayer.width!==W||diagramFadeLayer.height!==H){diagramFadeLayer.width=W;diagramFadeLayer.height=H;}
        const key=JSON.stringify([W,H,s,actual,current.local]);
        if(key!==diagramFadeKey){
          const layer=diagramFadeLayer.getContext('2d');layer.clearRect(0,0,W,H);
          diagramFadeLayout=D.draw(layer,W,H,s,actual,current.local);diagramFadeKey=key;
        }
        ctx.save();ctx.globalAlpha=alpha;ctx.drawImage(diagramFadeLayer,0,0);ctx.restore();
        if(!thin)activeLayout=diagramFadeLayout;
      }
    }
    return current?.s||{expand:0,visible:false};
  }
