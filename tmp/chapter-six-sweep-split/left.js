window.beginWait=async function(width){
  cancelAnimationFrame(raf);paused=true;
  const cfg=SCENE, {add,sub,mul,dot}=ProperPortal;
  cfg.settings={...settings,lightSpeed:1,rayMode:0,rayMix:0,doppler:true,colorShift:true,transferEnabled:false,dynamicScale:1,
    brightnessMin:.25,brightnessMax:4,budget:768,step:.08,fogDistance:0,exposure:1.5,debug:0,fov:103};
  const height=Math.round(width*1080/960);
  studioExportSize=[width,height];resize();setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  const rad=1.58,y=.26,phase=.40,omega=.16,contactAt=560;
  const planeAt=(8*Math.PI+phase)/omega;
  // Before the face reaches the stationary point, its boundary is at local z=a.
  const enterAt=planeAt-Math.asin(cfg.params.a/rad)/omega;
  const t0=enterAt-contactAt/60;
  const eye=add(cfg.mouths[0].center,[-rad*Math.cos(phase),y,rad*Math.sin(phase)]);
  const f=[.974,-.17,.145];
  camera.reset({chart:0,pair:0,q:eye},f,[0,1,0]);camera.setMode('free');camera.coordinateTime=t0;camera.properTime=0;
  const path=[];for(let k=0;k<543;k++){if(k)camera.update(1/60,{thrust:[0,0,0]});
    if(camera.frozen||camera.state.chart!==0||Math.hypot(...sub(camera.state.q,eye))>1.e-7)throw Error('Stationary flight '+k);
    path.push({state:structuredClone(camera.state),T:camera.coordinateTime,U:camera.U.slice(),E:camera.E.map(e=>e.slice())});}
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false}),view={size:[width,height],origin:[0,0],rect:[0,0,width,height]};
  window.waitFrame=k=>{const p=path[k];camera.state=p.state;camera.U=p.U;camera.E=p.E;camera.coordinateTime=p.T;camera.properTime=k/60;
    draw(view,true);ctx.drawImage(canvas,0,0,width,height);return film.toDataURL('image/jpeg',.978).split(',')[1];};
  return {eye,aim:f,mode:camera.mode,t0,last:path[542],enterAt,contactAt,width,height,actual:[canvas.width,canvas.height]};
};
