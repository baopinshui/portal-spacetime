window.beginWait=async function(W,probe){
  const cfg=FILM_CONFIG,p=FILM_POSE,samples=PROBE_SPEEDS,H=1080;
  cancelAnimationFrame(raf);paused=true;studioExportSize=[W,H];resize();
  setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  camera.reset({chart:0,pair:0,q:p.eye},p.f,p.up);camera.setMode('static');
  camera.coordinateTime=p.T;camera.properTime=p.T;
  const base=getState(),g0=geometry;
  ProperPortal.setup(g0);
  const view={size:[W,H],origin:[0,0],rect:[0,0,W,H]};
  const film=document.createElement('canvas');film.width=W;film.height=H;
  const ctx=film.getContext('2d',{alpha:false});
  const fullFov=2*Math.atan(W/960*Math.tan(p.fov*Math.PI/360))*180/Math.PI;
  window.waitFrame=async k=>{
    const c=probe?samples[k]:FILM_SPEEDS[k];
    if(lightC()!==c){
      const scaled=PortalUnits.rescale(base,c,g0);
      setScene(scaled);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;
    }
    settings.fov=fullFov;settings.debug=probe?60:0;
    if(lightC()!==c||Math.abs(camera.coordinateTime/c-p.T)>1e-9)throw Error('Incorrect lab time or light speed');
    draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL(probe?'image/png':'image/jpeg',.983).split(',')[1];
  };
  return {fullFov,samples,eye:p.eye,phi:p.phi};
};
