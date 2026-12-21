window.beginMatched=async function(width,probe){
  const {cfg,last}=/* CONFIG */;
  const {add,sub,mul,dot,norm,cross}=ProperPortal,unit=v=>mul(v,1/norm(v));
  const sat=x=>Math.max(0,Math.min(1,x));
  function ease(x,a,b){const t=sat((x-a)/(b-a));return t*t*t*(10+t*(-15+6*t));}
  function area(x,a,b){const t=sat((x-a)/(b-a));return (b-a)*t**4*(2.5+t*(-3+t))+Math.max(0,x-b);}
  const dt0=.07453494923569792*last.U[0],rate=.043,clock=k=>last.T+dt0*(k+1)+(rate-dt0)*area(k+1,0,110);
  const A=cfg.mouths[0],B=cfg.mouths[1],b0=B.center,v0=mul(last.U.slice(1),1/last.U[0]);
  const eye=[last.state.q],proper=[last.tau],velocity=k=>mul(v0,1-ease(k,-1,100));
  for(let k=0;k<1945;k++){
    const v=velocity(k),u=velocity(k-1),step=clock(k)-clock(k-1);
    eye.push(add(eye[k],mul(add(u,v),.5*step)));
    proper.push(proper[k]+.5*step*(Math.sqrt(1-dot(u,u))+Math.sqrt(1-dot(v,v))));
  }
  const range=norm(sub(eye.at(-1),b0)),s0=497.5,s1=clock(1126)-range,omega=2*Math.PI/(s1-s0-3.5);
  const mk=(tau,y=0,z=0,acc=0)=>({tau,omega:[0,y,z],a:[0,0,acc]});
  const spin=[mk(s0+3,omega),mk(s1-4,omega),mk(s1)];
  const accel=clock(1318)-range;
  A.motion.keys=[...A.motion.keys.slice(0,-2),mk(s0,0,.18),...spin,mk(accel+48)];
  // On this gluing both body y axes acquire the same sign in the developed face.
  B.motion={mode:'once',reference:475,keys:[mk(470),mk(s0),...spin,
    mk(accel),mk(accel+2,0,0,-.039),mk(accel+6,0,0,-.039),mk(accel+8),
    mk(accel+19),mk(accel+21,0,0,.039),mk(accel+25,0,0,.039),mk(accel+27),mk(accel+45)]};
  cfg.settings={...settings,lightSpeed:1,rayMode:0,rayMix:0,doppler:true,colorShift:true,transferEnabled:false,
    dynamicScale:1,brightnessMin:.25,brightnessMax:4,budget:768,step:.08,fogDistance:0,exposure:1.5,debug:0,fov:89};
  cancelAnimationFrame(raf);paused=true;
  const height=width*9/16,view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  studioExportSize=[width,height];resize();setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false}),up=[0,1,0];
  const track=()=>geometry.proper.tracks[1];
  function pose(k){
    const q=eye[k+1],v=velocity(k),T=clock(k),center=track().centerAt(T).z.slice(1);
    const aim=add(center,[0,.32*ease(k,1,132),0]),n=unit(sub(aim,q));
    camera.reset({chart:0,pair:0,q},n,up);camera.setMode('free');
    if(norm(v)>1e-12)camera._boost(camera.E.map(e=>dot(e.slice(1),v)/norm(v)),Math.atanh(norm(v)));
    const ray=camera.E.map(e=>e[0]+dot(n,e.slice(1)));
    camera.look(Math.atan2(ray[0],ray[2]),Math.atan2(ray[1],Math.hypot(ray[0],ray[2])));
    camera.look(0,0,Math.atan2(-dot(camera.E[0].slice(1),up),dot(camera.E[1].slice(1),up)));
    camera.coordinateTime=T;camera.properTime=proper[k+1];
    settings.fov=360/Math.PI*Math.atan(960/(940+224*ease(k,8,151)));
    return {q,v,T,center,aim};
  }
  function shape(k){return .3*(1-ease(k,1140,1208));}
  window.matchedFrame=k=>{
    const a=shape(k);
    if(Math.abs(params.a-a)>1e-12)setParameters({R:2,a,h:2*a/Math.PI},false);
    pose(k);draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  const zero=pose(-1),join=Math.max(...camera.E.flat().map((x,i)=>Math.abs(x-last.E.flat()[i])));
  if(join>1e-6)throw Error('Join '+join);
  let syncError=0,metricError=0;
  for(const t of [s0+4,(s0+s1)/2,s1-2]){
    const d=ProperPortal.data(geometry,0,t).map(ProperPortal.unfold);
    syncError=Math.max(syncError,norm(sub(d[0].w,d[1].w)),norm(d[0].a),norm(d[1].a));
    for(const chart of [1,2])for(const s of [-.29,0,.29]){
      const metric=ProperPortal.metric(geometry,{pair:0,chart,q:[.71,.33,s]},t),b=metric.b,W=cross(d[0].w,b.y);
      metricError=Math.max(metricError,Math.abs(metric.g[0][0]+1-dot(W,W)),...b.Z.map((z,i)=>Math.abs(metric.g[0][i+1]-dot(W,z))));
    }
  }
  if(syncError>1e-9||metricError>1e-9)throw Error('Flat face '+[syncError,metricError]);
  const samples=[-1,0,60,100,250,420,670,880,1110,1240,1380,1500,1620,1720,1850,1944].map(k=>{
    const p=pose(k),b=track().centerAt(p.T),normal=b.F[3].slice(1);
    return {k,...p,a:shape(k),beta:b.F[0].slice(1).map(x=>x/b.F[0][0]),normal,localControls:track().controls(b.tau)};
  });
  const comparison=[];
  if(probe){
    for(const k of [0,540,704,916,1040,1467,1570,1944]){
      window.matchedFrame(k);
      const x=Math.floor(width*.5)-10,y=Math.floor(height*.53)-10;
      const before=ctx.getImageData(x,y,20,20).data;
      settings.doppler=false;settings.colorShift=false;
      draw(view,true);ctx.drawImage(canvas,0,0);
      const after=ctx.getImageData(x,y,20,20).data;
      let sum=0,peak=0;
      for(let i=0;i<before.length;i++)if(i%4!==3){const err=Math.abs(before[i]-after[i]);sum+=err;peak=Math.max(peak,err);}
      comparison.push([k,sum/1200,peak]);
      settings.doppler=true;settings.colorShift=true;
    }
  }
  return {join,syncError,metricError,s0,s1,omega,accel,range,samples,comparison,renderer:getState().render.renderer};
};
