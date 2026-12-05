window.beginWait=async function(width){
  const route=ROUTE_DATA,{cfg,frames}=route,H=1080;
  cancelAnimationFrame(raf);paused=true;studioExportSize=[width,H];resize();
  cfg.params={R:2,a:.3,h:2*.3/Math.PI};
  cfg.settings={...cfg.settings,fov:96,debug:0,step:.08,budget:1024};
  setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  const view={size:[width,H],origin:[0,0],rect:[0,0,width,H]};
  const film=document.createElement('canvas');film.width=width;film.height=H;
  const ctx=film.getContext('2d',{alpha:false});
  window.waitFrame=k=>{
    const p=frames[k];
    if(Math.abs(params.a-p.a)>1e-10)setParameters({R:2,a:p.a,h:2*p.a/Math.PI},false);
    camera.reset({chart:0,pair:0,q:p.eye},p.f,[0,1,0]);
    camera.setMode('static');
    if(p.velocity.some(v=>v!==0)){
      camera.U=PortalMotion.boost([1,0,0,0],p.velocity);
      camera.E=camera.E.map(e=>PortalMotion.boost(e,p.velocity));
    }
    camera.coordinateTime=p.T;camera.properTime=p.T;settings.fov=p.fov;
    draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  return {width,height:H};
};
