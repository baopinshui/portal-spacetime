window.beginWait=async function(width){
  const {cfg,steady,frames}=ROUTE_DATA,H=1080;
  cancelAnimationFrame(raf);paused=true;studioExportSize=[width,H];resize();
  cfg.settings={...cfg.settings,debug:0,step:.06,budget:1800,doppler:true,colorShift:true};
  const transition=cfg.mouths[0];let steadyActive=false;
  async function install(useSteady){
    cfg.mouths[0]=useSteady?steady:transition;
    setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();steadyActive=useSteady;
  }
  await install(false);
  const view={size:[width,H],origin:[0,0],rect:[0,0,width,H]};
  const film=document.createElement('canvas');film.width=width;film.height=H;
  const ctx=film.getContext('2d',{alpha:false});
  window.waitFrame=async k=>{
    const p=frames[k];
    if((k>=133)!==steadyActive)await install(k>=133);
    if(Math.abs(params.a-p.a)>1e-10)setParameters({R:2,a:p.a,h:2*p.a/Math.PI},false);
    camera.reset({chart:0,pair:0,q:p.eye},p.f,p.up);camera.setMode('static');
    camera.coordinateTime=p.T;camera.properTime=p.T;settings.fov=p.fov;
    settings.fogDistance=p.fogDistance;
    draw(view,true);ctx.drawImage(canvas,0,0);return film.toDataURL('image/jpeg',.977).split(',')[1];
  };return true;
};
