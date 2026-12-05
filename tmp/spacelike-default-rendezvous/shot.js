window.startReturn=function(source,setup){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
 const C=PortalStudioCore,{add,sub,mul,mix,unit,dot}=C, W=ClockWorldlines;
 const vel=[0,0,-.8],zero=[0,0,0],U0=[1,0,0,0],up=[0,1,0],beta=.8;
 const native=getState();const scene=structuredClone(setup);delete scene.camera;
 Object.assign(scene.settings,{doppler:true,colorShift:true,timeScale:0,budget:512});
 const A=scene.mouths[0].center,B=scene.mouths[1].center;
 for(const o of scene.objects)if(o.id!=='ground')o.proper=o.id==='B-rim-clock'?-.8*1.22:0;
 const still=structuredClone(scene);
 still.mouths[1].velocity=zero;
 const rc=still.objects.find(o=>o.id==='B-rim-clock');
 rc.velocity=zero;rc.position=add(B,[.85,.27,-1.22]);rc.proper=0;
 let mode;function load(m){if(mode!==m){setScene(m==='still'?still:scene);mode=m;}}
 load('live');
 const box=scene.objects.find(o=>o.id==='incoming-lab-clock'),waiting=box.position;
 const track=W.build(box,geometry),enter=track.events[0].event[0],exit=track.events[1].event[0],sout=track.events[1].elapsedProper;
 const seg=track.segments[2],v=seg.U.slice(1).map(x=>x/seg.U[0]);
 const at=t=>add(seg.O.slice(1),mul(v,t-seg.O[0]));
 const fly=exit+dot(sub(waiting,at(exit)),v)/dot(v,v),sfly=sout+(fly-exit)*.6;
 const limit=x=>Math.max(0,Math.min(1,x)),ease=x=>{x=limit(x);return x*x*x*(10+x*(-15+6*x));};
 const ramp=(k,a,b)=>ease((k-a)/(b-a));
 // Monotone cubic interpolation keeps the simulated time and its speed continuous at voice cues.
 function animation(keys,k){
  if(k<=keys[0][0])return keys[0][1];
  const last=keys.length-1;if(k>=keys[last][0])return keys[last][1];
  const slope=i=>(keys[i+1][1]-keys[i][1])/(keys[i+1][0]-keys[i][0]);
  const tangent=i=>{if(i===0||i===last)return 0;const a=slope(i-1),b=slope(i);return a*b<=0?0:2*a*b/(a+b);};
  const i=keys.findIndex((p,j)=>j>0&&k<=p[0])-1,n=keys[i+1][0]-keys[i][0],u=(k-keys[i][0])/n;
  return (1+2*u)*(1-u)**2*keys[i][1]+n*u*(1-u)**2*tangent(i)+u*u*(3-2*u)*keys[i+1][1]-n*u*u*(1-u)*tangent(i+1);
 }
 const times=[[0,0],[620,0],[666,10],[755,45],[1052,174],[1140,240],[1220,240],[1350,275],[1490,326],[1585,351],[1688,enter],[1713,sout+.27],[1812,sout+5],[1900,sfly-1],[1970,sfly-.14],[2040,sfly+.14],[2160,sfly+1.3],[2207,sfly+2.2]];
 const baseBear=-.42+.00062*(2749-1579-112-56)+.00062*756-.00146*756*.5-.48;
 const startAim=[.25,-.10,4],startEye=add(startAim,[34*Math.sin(baseBear),8.25,-34*Math.cos(baseBear)]);
 function pose(eye,aim,t,speed=zero){
  camera.reset({chart:0,pair:0,q:eye},unit(sub(aim,eye)),up);
  const p=C.snapshot(camera);p.coordinateTime=t;p.properTime=t;
  p.U=PortalMotion.boost(U0,speed);p.E=p.E.map(e=>PortalMotion.boost(e,speed));return p;
 }
 function project(p,point,fov,w=1920){
  const d=sub(point,p.state.q),f=p.E[2].slice(1),r=p.E[0].slice(1),u=p.E[1].slice(1);
  const sc=w/(2*Math.tan(fov*Math.PI/360)*dot(d,f));
  return [w/2+dot(d,r)*sc,540-dot(d,u)*sc];
 }
 const farEye=[-242,312,118],farAim=[0,0,146];
 function overhead(k){
  const q=ramp(k,0,320),ang=baseBear-.00084*Math.min(k,100)*(1-ramp(k,0,160));
  const initial=add(startAim,[34*Math.sin(ang),8.25,-34*Math.cos(ang)]);
  const eye=add(mix(initial,farEye,q),[-5*Math.sin(Math.PI*q),10*Math.sin(Math.PI*q),0]);
  return pose(eye,mix(startAim,farAim,q),0);
 }
 function bLocal(k){
  const around=ramp(k,697,945);
  const angle=.24+.00040*(k-670)+around*(Math.PI-.52);
  const r=7.7+.6*(1-around);
  return [r*Math.sin(angle),1.05+.52*Math.cos(angle),r*Math.cos(angle)];
 }
 function bPose(k,t,launch=1){
  const q=bLocal(k),focus=[0,-.04,0],p=pose(q,focus,0);
  const speed=[0,0,-Math.tanh(launch*Math.atanh(beta))],h=1/Math.sqrt(1-speed[2]**2);
  p.state.q=add(add(B,[0,0,speed[2]*t]),[q[0],q[1],q[2]/h]);p.coordinateTime=t;p.properTime=.6*t;
  p.U=PortalMotion.boost(U0,speed);p.E=p.E.map(e=>PortalMotion.boost(e,speed));return p;
 }
 function aPose(k,t){
  const basis=scene.mouths[0].basis,a=.15+.00058*(k-705);
  const pos=add(add(add(A,mul(basis[2],7.2*Math.cos(a))),mul(basis[0],7.2*Math.sin(a))),[0,.80+.15*Math.sin(a),0]);
  return pose(pos,add(A,[0,-.12,0]),t);
 }
 const parked=add(waiting,[.94,.52,-3.15]),initialDir=unit([-.17,-.09,1]);
 const parkedPose=pose(parked,add(parked,initialDir),330);
 function ride(s){
  const r=geometry.advance4({chart:0,pair:0,q:parked},330,U0,s-330,parkedPose.E);
  if(!r.ok)throw Error('camera crossing '+s+' '+r.reason);
  return {state:r.state,coordinateTime:r.time,U:r.k,E:r.vectors,properTime:s,mode:'static'};
 }
 const anchor=ride(385);
 if(anchor.state.chart!==0||Math.abs(anchor.U[0]-5/3)>1e-5)throw Error('camera exit');
 const camV=anchor.U.slice(1).map(x=>x/anchor.U[0]);
 function eyeAt(t){return add(anchor.state.q,mul(camV,t-anchor.coordinateTime));}
 const groundNear=eyeAt(fly),closestT=fly+dot(sub(waiting,groundNear),camV)/dot(camV,camV);
 const lateral=sub(add(waiting,[0,2.65,0]),eyeAt(closestT));
 const delta=sub(add(eyeAt(fly),lateral),at(fly)),dv=dot(delta,camV),v2=dot(camV,camV);
 const delay=(dv+Math.sqrt(dv*dv+(1-v2)*dot(delta,delta)))/(1-v2);
 const cameraFly=385+(fly+delay-anchor.coordinateTime)*.6;
 function follower(k,s){
  const transitDelay=Math.hypot(...sub(parked,waiting)); const p=ride(s+transitDelay*ramp(k,1550,1650)+(cameraFly-sfly-transitDelay)*ramp(k,1720,1883));
  if(p.state.chart===0&&p.U[0]>1.2){
   const rise=ramp(k,1780,1888),arc=ramp(k,1810,1930);
   const eye=add(p.state.q,[lateral[0]*arc,lateral[1]*rise,lateral[2]*arc]),t=p.coordinateTime;
   const d=sub(at(t),eye),vv=dot(d,v),dt=dot(d,d)/(Math.sqrt(vv*vv+(1-dot(v,v))*dot(d,d))+vv);
   const moving=at(t-dt),past=waiting;
   const blend=.45*ramp(k,1800,1905)*(1-.75*ramp(k,2110,2230));
   const target=mix(moving,past,blend),look=unit(sub(target,eye));
   const ray=PortalMotion.boost([1,...mul(look,-1)],mul(camV,-1));
   const prior=unit(PortalMotion.boost(p.E[2],mul(camV,-1)).slice(1));
   const aim=unit(mix(prior,unit(mul(ray.slice(1),-1)),ramp(k,1770,1880)));
   return pose(eye,add(eye,aim),t,camV);
  }return p;
 }
 function view(p,fov,x,w){C.install(camera,p);settings.fov=fov;draw({rect:[x,0,w,1080],origin:[x,0],size:[w,1080]},true);}
 const film=document.createElement('canvas');film.width=1920;film.height=1080;const ctx=film.getContext('2d');
 const leftCol='#ffdc88',rightCol='#91e9fa';
 function symbol(x,y,index,col){
  ctx.fillStyle=col;ctx.font='italic 34px Cambria Math, Georgia';ctx.fillText('t',x,y);
  ctx.font='22px Cambria Math, Georgia';ctx.fillText(index,x+13,y+7);
 }
 function panel(k,ta,tb){
  const alpha=ramp(k,208,277);if(!alpha)return;
  ctx.save();ctx.globalAlpha*=alpha;ctx.fillStyle='rgba(17,23,32,.77)';ctx.fillRect(49,43,238,185);
  const rows=[['BB',tb,rightCol],['AA',ta,leftCol],['AB',ta,leftCol],['BA',tb,rightCol]];
  rows.forEach(([key,num,col],i)=>{const y=80+i*42;symbol(65,y,key.toLowerCase(),col);ctx.fillStyle='white';ctx.font='29px Cambria Math, Georgia';ctx.fillText('= '+num.toFixed(2)+' s',123,y);});ctx.restore();
 }

 const incoming={"k":418.25,"axes":[[-0.9858558466698175,6.591949208711867e-17,-0.1675954939338689],[-0.01481206021865666,0.9960868469918882,0.08712976599209843],[-0.1669396671226356,-0.08837982377080718,0.9819980418978567]],"fov":76,"speed":[0,0,0],"eye":[-5.140000000000001,1.46,2.2500000000000004],"elapsed":24.60462977587256,"lab":263.65519562287705,"t":263.65519562287705};
 const startPoint=incoming.eye,endTime=incoming.lab;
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
 const lastRay=PortalMotion.boost([1,...mul(incoming.axes[2],-1)],incoming.speed);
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
 const cross3=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]; const forwardWide=unit(sub(wideAim,wide)),rightWide=unit(cross3(forwardWide,up)),upWide=unit(cross3(rightWide,forwardWide));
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
    let q=mouth?layout.mouths[+mouth[1]].center:o?o.position:at(incoming.t);
    if(outgoing&&key==='m1')q=add(B,mul(vel,incoming.t));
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
  const speed=mul(incoming.speed,1-w);
  return lookWithBoost(eye,mix(focusStart,wideAim,u),incoming.t+0.181135123954*Math.min(k,135),speed);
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
    p=pull(k);fov=mix(incoming.fov,66,ramp(k,9,127));
  }else{
    t=animation(tkeys,k)-.15*ramp(k,1040,1179);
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
 window.checkFormation=()=>{
  stage(1179,false);
  const four=PortalMotion.boost(U0,loop.velocity),g=four[0],samples=[];
  for(const k of [1012,1100,1179]){
    const t=animation(tkeys,k)-.15*ramp(k,1040,1179);
    const zbox=vc*(t-P),eyeZ=zbox-gap,hitT=t+vc*gap/(1-vc*vc);
    const r=geometry.advance4({chart:0,pair:0,q:loop.position},0,four,hitT/g,[]);
    const front=r.state.q[2]+g*loop.size[2];
    if(!r.ok||r.state.chart!==0||Math.abs(r.state.q[2]-vc*(hitT-P))>1e-7||
       Math.abs(r.k[3]/r.k[0]-vc)>1e-8||Math.abs(front)>3.3)throw Error('loop actor verification '+JSON.stringify(r));
    samples.push([k,eyeZ,r.state.q[2],front,g*gap]);
  }
  return samples;
 };
 return {frames:N,period:P,vc,accelT,zStart,nativeProps:def.objects.map(o=>o.id)};
};


