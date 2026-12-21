window.beginRoll=async function(width){
  const {cfg,saved,dt,delta}=/* CONFIG */;
  const {add,sub,mul,dot,norm}=ProperPortal;
  const unit=v=>mul(v,1/norm(v));
  function ease(k,a,b){const t=Math.min(1,Math.max(0,(k-a)/(b-a)));return t**3*(10+t*(-15+6*t));}
  function integral(k,a,b){const t=Math.min(1,Math.max(0,(k-a)/(b-a)));return (b-a)*t**4*(2.5+t*(-3+t))+Math.max(0,k-b);}
  const A=cfg.mouths[0].center,rel=sub(sub(saved.eye,A),delta),az=Math.atan2(rel[2],rel[0]),r=Math.hypot(rel[0],rel[2]);
  function rig(k){
    const i=k+1,angle=az+.00213*(i-integral(i,6,72));
    const d=r+.37*ease(i,0,98);
    const eye=add(A,[d*Math.cos(angle)+delta[0],(saved.eye[1]-A[1])*(1-ease(i,0,103)),d*Math.sin(angle)+delta[2]]);
    const aim=add(A,[0,.01+.66*ease(i,0,103),0]);
    const T=saved.T+dt*i+.062*(integral(i,0,28)-integral(i,95,145));
    return {eye,aim,T};
  }
  const final=rig(180),dir=unit(sub(final.eye,A));
  const yaw0=Math.atan2(dir[0],dir[2]),nearPhase=(saved.T-norm(sub(saved.eye,A)))*.16;
  const yaw=yaw0+Math.ceil((nearPhase-yaw0)/Math.PI)*Math.PI;
  const stopTime=yaw/.16+1.4,ref=390;
  function key(t,y,z){return {tau:t,a:[0,0,0],omega:[0,y,z]};}
  const m=cfg.mouths[0],cs=Math.cos(.16*ref),sn=Math.sin(.16*ref);
  m.basis=[[cs,0,-sn],[0,1,0],[sn,0,cs]];
  m.motion={mode:'once',reference:ref,keys:[
    key(320,0,0),key(324,.16,0),key(stopTime-2.8,.16,0),key(stopTime,0,0),
    key(stopTime+2.5,0,.18),key(490,0,.18),key(495,0,0)
  ]};
  cfg.settings={...settings,lightSpeed:1,rayMode:0,rayMix:0,doppler:true,colorShift:true,
    transferEnabled:false,dynamicScale:1,brightnessMin:.25,brightnessMax:4,budget:768,
    step:.08,fogDistance:0,exposure:1.5,debug:0,fov:89};
  cancelAnimationFrame(raf);paused=true;
  const height=width*9/16,view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  studioExportSize=[width,height];resize();setScene(cfg);await prepareProperRenderer();
  cancelAnimationFrame(raf);paused=true;resize();settings.fov=Math.atan(960/940)*360/Math.PI;
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false});
  window.rollFrame=k=>{
    const {eye,aim,T}=rig(k);
    camera.reset({chart:0,pair:0,q:eye},unit(sub(aim,eye)),[0,1,0]);camera.setMode('static');
    camera.coordinateTime=T;camera.properTime=T;draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  const tr=geometry.proper.tracks[0],samples=[-1,0,25,55,85,110,145,180,250,480,715].map(k=>{
    const pose=rig(k),sight=sub(pose.eye,A),retarded=pose.T-norm(sight),f=tr.at(retarded);
    return {k,...pose,retarded,face:Math.abs(dot(unit(sight),f.F[3].slice(1))),omega:f.w,normal:f.F[3].slice(1)};
  });
  if(samples.at(-1).face<.99999||Math.abs(samples.at(-1).omega[2]-.18)>1e-5)throw Error('Face-on spin '+JSON.stringify(samples));
  return {stopTime,ref,mouth:m,samples,renderer:getState().render.renderer};
};
