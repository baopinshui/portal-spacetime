window.beginWait=async function(width){
  cancelAnimationFrame(raf);paused=true;
  const cfg=SCENE, {add,sub,mul,dot}=ProperPortal;
  cfg.settings={...settings,lightSpeed:1,rayMode:0,rayMix:0,doppler:true,colorShift:true,transferEnabled:false,dynamicScale:1,
    brightnessMin:.25,brightnessMax:4,budget:768,step:.08,fogDistance:0,exposure:1.5,debug:0,fov:103};
  const height=Math.round(width*1080/1920);
  studioExportSize=[width,height];resize();setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  const rad=1.58,y=.26,phase=.40,omega=.16,contactAt=560;
  const planeAt=(8*Math.PI+phase)/omega;
  // Before the face reaches the stationary point, its boundary is at local z=a.
  const enterAt=planeAt-Math.asin(cfg.params.a/rad)/omega;
  const t0=enterAt-contactAt/60;
  const eye=add(cfg.mouths[0].center,[-rad*Math.cos(phase),y,rad*Math.sin(phase)]);
  const axisTarget=cfg.mouths[0].center;
  const aim=sub(axisTarget,eye), f=mul(aim,1/Math.hypot(...aim));
  camera.reset({chart:0,pair:0,q:eye},f,[0,1,0]);camera.setMode('free');camera.coordinateTime=t0;camera.properTime=0;
  const clamp=t=>Math.max(0,Math.min(1,t));
  const ease=(k,a,b)=>{const u=clamp((k-a)/(b-a));return u**3*(10+u*(-15+6*u));};
  const area=(k,a,b)=>{const u=clamp((k-a)/(b-a));return (b-a)*(u**6-3*u**5+2.5*u**4)+Math.max(k-b,0);};
  const tau=k=>(k+1.4*(area(k,600,752)-area(k,810,941)))/60;
  const path=[];
  for(let k=0;k<=1396;k++){
    if(k)camera.update(tau(k)-tau(k-1),{thrust:[0,0,0]});
    if(camera.frozen)throw Error(camera.lastError+' at '+k);
    path.push({state:structuredClone(camera.state),T:camera.coordinateTime,tau:camera.properTime,U:camera.U.slice(),E:camera.E.map(e=>e.slice())});
  }
  const speed=k=>Math.hypot(...sub(path[k+1].state.q,path[k].state.q))/(path[k+1].T-path[k].T);
  const entry=path.findIndex(p=>p.state.chart!==0);
  const ratio=speed(941)/speed(entry+1);
  if(entry!==560||ratio>.020)throw Error('Trajectory mismatch '+[entry,ratio]);
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false}),view={size:[width,height],origin:[0,0],rect:[0,0,width,height]};
  window.waitFrame=k=>{const p=path[k];camera.state=p.state;camera.U=p.U;camera.E=p.E;camera.coordinateTime=p.T;camera.properTime=p.tau;
    const spread=ease(k,462,534),focal=480/Math.tan(103*Math.PI/360);
    // Keep the old half-frame exactly at the join, then progressively widen the lens coverage.
    const focalEnd=960/Math.tan(122*Math.PI/360);
    settings.fov=360/Math.PI*Math.atan(960/(focal+(focalEnd-focal)*spread));
    draw(view,true);ctx.drawImage(canvas,0,0,width,height);return film.toDataURL('image/jpeg',.978).split(',')[1];};
  return {eye,aim:f,mode:camera.mode,t0,entry,ratio,entrySpeed:speed(entry+1),targetSpeed:speed(941),target:path[941],axisTarget,initial:path[0],last:path[1395],enterAt,contactAt,width,height,actual:[canvas.width,canvas.height]};
};
