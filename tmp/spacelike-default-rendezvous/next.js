 const snapshot=()=>({params:{...params},mouths:structuredClone(geometry.mouths),objects:structuredClone(sceneObjects),segments:structuredClone(bodySegments)});
 const oldLayout=snapshot();
 const def={params:native.params,mouths:native.mouths,objects:native.objects,settings:{...native.settings,fogDistance:0,transferEnabled:false,budget:512}};
 if(def.mouths.length!==4||!def.objects.some(o=>o.id==='loopClock'&&o.loopPair===1))throw Error('v3.3 default loop is missing');
 setScene(def);const newLayout=snapshot();
 const loop=def.objects.find(o=>o.id==='loopClock'),trace=W.build(loop,geometry);
 const P=trace.period,vc=loop.velocity[2],zFinal=vc*(-.50),gap=1.70;
 const accelDt=1.45,coastDt=.60,accelT=P-.50-coastDt-accelDt;
 const zStart=zFinal-gap-vc*(coastDt+.5*accelDt);
 const entry=[-.88,.60,zStart],wide=[-17.8,10.2,-27],wideAim=[0,.4,-2];
 const lastRay=PortalMotion.boost([1,...mul(startLook,-1)],camV);
 const initialWorldDir=unit(mul(lastRay.slice(1),-1)),focusStart=add(startPoint,mul(initialWorldDir,4.8));
 const outPaths={
  m0:[-72,16,24],m1:[108,36,-45],
  'ground-clock-left':[81,13,-32],'ground-clock-right':[-41,61,-41],
  'incoming-lab-clock':[68,44,-44],returning:[-79,39,-40]
 };
 const inPaths={m0:[-70,22,16],m1:[64,49,-19],m2:[-72,33,-41],m3:[74,8,-25],
  loopClock:[-72,52,-17],clock1:[36,59,-35],sphere1:[112,12,-41],sphere2:[-65,12,-26],
  sphere3:[75,50,35],box1:[-94,26,23],box2:[45,52,-33],platformB:[110,13,-36],axisx:[-61,4,-32],axisz:[33,28,-28]};
 const oldOrder=['ground-clock-right','m0','returning','ground-clock-left','incoming-lab-clock','m1'];
 const newOrder=['platformB','m0','m3','box2','sphere2','m1','clock1','m2','box1','sphere1','axisx','sphere3','loopClock','axisz'];
 const forwardWide=unit(sub(wideAim,wide)),rightWide=unit(C.cross(forwardWide,up)),upWide=unit(C.cross(rightWide,forwardWide));
 const anglesOut={m0:154,m1:22,'ground-clock-left':-13,'ground-clock-right':76,'incoming-lab-clock':-160,returning:123};
 const anglesIn={m0:170,m1:25,m2:110,m3:-18,loopClock:58,clock1:143,sphere1:11,sphere2:-152,sphere3:48,box1:157,box2:84,platformB:3,axisx:-151,axisz:-23};
 const offsets=new Map();
 function shift(layout,outgoing,k,key){
   if(key==='ground')return zero;
   const id=(outgoing?'o':'i')+key,order=outgoing?oldOrder:newOrder,i=order.indexOf(key);
   if(i<0)throw Error('unstaged actor '+key);
   if(!offsets.has(id)){
    const mouth=/^m(\d)$/.exec(key);
    const o=layout.objects.find(x=>x.id===key);
    let q=mouth?layout.mouths[+mouth[1]].center:o?o.position:at(lastPose.coordinateTime);
    if(outgoing&&key==='m1')q=add(B,mul(vel,lastPose.coordinateTime));
    const d=sub(q,wide),depth=Math.max(8,dot(d,forwardWide)),tangent=Math.tan(66*Math.PI/360);
    const a=(outgoing?anglesOut:anglesIn)[key]*Math.PI/180,dx=Math.cos(a),dy=Math.sin(a);
    const pad=(key==='platformB'?Math.hypot(...o.size):mouth?3.45:o?Math.hypot(...o.size):1.2)+1.7;
    const hx=depth*tangent+pad,hy=depth*tangent*1080/1920+pad;
    const tx=(Math.sign(dx||1)*hx-dot(d,rightWide))/dx,ty=(Math.sign(dy||1)*hy-dot(d,upWide))/dy;
    const reach=Math.max(5,Math.min(tx>0?tx:1e5,ty>0?ty:1e5));
    offsets.set(id,add(mul(rightWide,dx*reach),mul(upWide,dy*reach)));
   }
   const n=outgoing?(k-106-i*2.1)/(127-i*2.1):(k-235-i*.52)/(141+i*.5);
   const u=outgoing?limit(n):1-limit(n),f=u*u*(2.25-1.25*u);
   return add(mul(offsets.get(id),f),[0,1.15*Math.sin(Math.PI*f),0]);
 }
 let loaded='';
 function stage(k,old){
   const lay=old?oldLayout:newLayout;
   const key=old?'old':'new';
   if(loaded!==key){
    setScene(old?scene:def);loaded=key;
   }
   if(!(old?k>101:k<393)){
    if(!old&&loaded==='new'&&window.lastStaged){setScene(def);window.lastStaged=false;}
    return;
   }
   window.lastStaged=true;
   mouthConfigs=lay.mouths.map((m,i)=>({...m,center:add(m.center,shift(lay,old,k,'m'+i))}));
   params={...lay.params};geometry=makeGeometry(params);camera.geometry=geometry;ProperPortal.setup(geometry);
   bodySegments=lay.segments.map(s=>{
    if(s.chart!==0||s.id==='ground')return s;
    let id=s.id;
    if(id.startsWith('marker'))id='m'+id.slice(6);
    if(id==='A-rim-clock')id='m0';if(id==='B-rim-clock')id='m1';
    if(old&&id==='incoming-lab-clock'&&Math.abs(s.U[1])>.1)id='returning';
    const v=shift(lay,old,k,id);
    const n={...s,O:[s.O[0],...add(s.O.slice(1),v)],
     clipPlanes:s.clipPlanes.map(p=>({...p,c:p.c-dot(p.n.slice(1),v)}))};
    if(s.periodCenter)n.periodCenter=add(s.periodCenter,v);return n;
   });
   packScene();
 }
 function lookWithBoost(eye,target,t,vel){
  const sight=unit(sub(target,eye)),ph=PortalMotion.boost([1,...mul(sight,-1)],mul(vel,-1));
  return pose(eye,add(eye,unit(mul(ph.slice(1),-1))),t,vel);
 }
 function pull(k){
  const u=ramp(k,0,133),w=ramp(k,0,106);
  const eye=add(mix(startPoint,wide,u),[-1.4*Math.sin(Math.PI*u),1.5*Math.sin(Math.PI*u),0]);
  const speed=mul(unit(camV),Math.tanh((1-w)*Math.atanh(beta)));
  return lookWithBoost(eye,mix(focusStart,wideAim,u),lastPose.coordinateTime+.012*k,speed);
 }
 const launch=696,matched=1012,N=1180;
 const tkeys=[[390,0],[475,2],[580,7.7],[launch,accelT],[matched,accelT+accelDt],[N-1,P-.50]];
 function approach(k,t){
  const u=ramp(k,389,launch),v=ramp(k,413,launch);
  const p1=[-23.4,12.0,-8.6],p2=[-6.1,3.2,1.4],v0=1-u;
  const eye=wide.map((v,i)=>v0**3*v+3*v0*v0*u*p1[i]+3*v0*u*u*p2[i]+u**3*entry[i]);
  const aim=mix(wideAim,[0,0,vc*(accelT-P)],v);
  return pose(eye,aim,t);
 }
 window.returnFrame=k=>{
  const old=k<235;stage(k,old);
  let p,fov,t=0,speed=0,dz=0;
  if(old){
    p=pull(k);fov=mix(85,66,ramp(k,9,127));
  }else{
    t=animation(tkeys,k);
    settings.rayMix=ramp(k,397,428);settings.rayMode=Number(k>=397);
    if(k<launch){p=approach(k,t);fov=mix(66,91,ramp(k,443,686));}
    else{
     const u=limit((t-accelT)/accelDt);
     speed=vc*u*u*(3-2*u);
     const z=zStart+vc*accelDt*(u**3-.5*u**4)+vc*Math.max(0,t-accelT-accelDt);
     const eye=[entry[0],entry[1],z],zBox=vc*(t-P);dz=zBox-z;
     const gamma=1/Math.sqrt(1-speed*speed);
     const inFrame=dz/(gamma*(1-speed*vc));
     const dir=unit([-eye[0],-eye[1],inFrame]);
     p=pose(eye,add(eye,dir),t,[0,0,speed]);fov=91-9*ramp(k,launch+20,matched);
     if(k>=matched&&(Math.abs(dz-gap)>1e-8||Math.abs(speed-vc)>1e-8||Math.abs(z)>=3.3||Math.abs(zBox+vc*speed*dz/(1-vc*speed))>=3.3))throw Error('comoving framing invalid '+k);
    }
  }
  view(p,fov,0,1920);ctx.drawImage(canvas,0,0);
  if(k<61){ctx.save();ctx.globalAlpha=1-ramp(k,6,61);panel(2206,endTime/24,endTime*.6/24);ctx.restore();}
  window.lastPoseInfo={k,t,eye:p.state.q,U:p.U,dz,ray:settings.rayMix};
  return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 return {frames:N,period:P,vc,accelT,zStart,nativeProps:def.objects.map(o=>o.id)};
};
