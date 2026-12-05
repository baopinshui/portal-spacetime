window.beginFollow=async function(width,probe){
  cancelAnimationFrame(raf);paused=true;
  const {add,sub,mul,dot,cross}=ProperPortal;
  const unit=v=>mul(v,1/Math.hypot(...v)),mix=(a,b,u)=>a.map((x,i)=>x+(b[i]-x)*u);
  const up=[0,1,0],axis=a=>[Math.cos(a),0,-Math.sin(a)],normal=a=>[Math.sin(a),0,Math.cos(a)];
  /* ease */
  /* incoming rig */
  const cfg=/* existing scene */;
  const height=width*9/16,view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  cfg.settings={...settings,lightSpeed:1,rayMode:0,rayMix:0,doppler:true,colorShift:true,
    transferEnabled:false,dynamicScale:1,brightnessMin:.25,brightnessMax:4,budget:768,
    step:.08,fogDistance:0,exposure:1.5,debug:0,fov:67};
  studioExportSize=[width,height];resize();
  setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  const A=geometry.proper.tracks[0],origin=cfg.mouths[0].center,omega=.16;
  const r=5.55,finalFov=95.5,delay=r-cfg.params.a;
  const phi=v=>Math.atan2(v[0],v[2]),turn=2*Math.PI;
  const unwrap=(v,around)=>v+turn*Math.round((around-v)/turn);
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false});
  const approach=122,frame0=1053;
  function rig(k){
    const previousT=tau(frame0+k),T=18+(previousT-assembly)*.074;
    const incoming=pose(previousT),oldRel=sub(incoming.eye,origin);
    // The front cap centre is exactly a metres along the emission-time normal.
    // At reception the camera is r metres out along that same normal (c=1).
    const normalAtEmission=A.centerAt(T-delay).F[3].slice(1);
    const targetYaw=unwrap(phi(normalAtEmission),omega*(T-delay));
    const join=ease(k,0,approach);
    const initialYaw=unwrap(phi(oldRel),omega*(18+(tau(frame0)-assembly)*.074));
    const az=initialYaw+(targetYaw-initialYaw)*join;
    const radius=Math.hypot(oldRel[0],oldRel[2])*(1-join)+r*join;
    const eye=add(origin,add(mul(normal(az),radius),mul(up,oldRel[1]*(1-join))));
    const aim=mix(incoming.aim,origin,join);
    const f=unit(sub(aim,eye)),right=unit(cross(f,up)),screenUp=cross(right,f);
    return {T,eye,aim,f,screenUp,az,join,fov:incoming.fov+(finalFov-incoming.fov)*join};
  }
  window.followFrame=k=>{
    const c=rig(k);camera.reset({chart:0,pair:0,q:c.eye},c.f,c.screenUp);
    camera.coordinateTime=c.T;camera.properTime=c.T;
    settings.fov=c.fov;settings.debug=probe?60:0;
    if(camera.U.some((x,i)=>x!==(i===0?1:0)))throw Error('Camera must sample the lab rest frame');
    view.origin[1]=-44*width/1920*c.join;draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL(probe?'image/png':'image/jpeg',.977).split(',')[1];
  };
  const settled=rig(approach),last=rig(592);
  const emitted=add(origin,mul(A.centerAt(settled.T-delay).F[3].slice(1),cfg.params.a));
  const residual=Math.abs(Math.hypot(...sub(settled.eye,emitted))-delay);
  const rate=(last.az-settled.az)/(last.T-settled.T);
  const normalError=Math.hypot(...add(settled.f,A.centerAt(settled.T-delay).F[3].slice(1)));
  if(normalError>1e-8||residual>1e-7||Math.abs(rate-omega)>1e-7)throw Error('Retarded phase mismatch: '+[residual,rate]);
  const pillar=cfg.objects.find(o=>o.id==='box1');
  if(pillar.angles.some(v=>v!==0) || pillar.velocity.some(v=>v!==0))throw Error('Expected fixed axis-aligned green pillar');
  const q=sub(pillar.position,origin);
  const nearestRadius=Math.hypot(Math.max(0,Math.abs(q[0])-pillar.size[0]), Math.max(0,Math.abs(q[2])-pillar.size[2]));
  // The convex cylinder contains the camera and the full entrance rim, so
  // their direct sightlines clear the pillar at every angle of a full orbit.
  const orbitClearance=nearestRadius-r;
  const distanceToPillar=p=>Math.hypot(...sub(p,pillar.position).map((v,i)=>Math.max(0,Math.abs(v)-pillar.size[i])));
  let approachClearance=Infinity;
  for(let k=0;k<=approach;k+=.25)approachClearance=Math.min(approachClearance,distanceToPillar(rig(k).eye));
  if(orbitClearance<=0||approachClearance<=0)throw Error('Camera intersects green pillar');
  return {orbitClearance,approachClearance,rate,delay,normalError,
    currentOffsetDegrees:(settled.az-omega*settled.T)*180/Math.PI,residual,
    radius:r,eyeHeight:0,settings:cfg.settings,samples:[-1,0,45,85,122,232,406,477,592].map(k=>[k,rig(k)])};
};
