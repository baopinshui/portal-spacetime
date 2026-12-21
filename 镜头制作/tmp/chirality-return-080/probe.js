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
 const loop=def.objects.find(o=>o.id==='loopClock');
 const vc=.95;
 loop.name='循环时钟 · 0.95c';loop.velocity=[0,0,vc];
 setScene(def);const newLayout=snapshot(),trace=W.build(loop,geometry);
 const fps=60,N=1180,settle=444,launch=865,matched=1068;
 const gamma=1/Math.sqrt((1-vc)*(1+vc)),uFinal=gamma*vc;
 const P=trace.period,lap=vc*P/2,clockReference=1.5*P;
 const duration=(matched-launch)/fps,coast=(N-1-matched)/fps;
 // d=exp(rapidity) varies as a half cosine in camera proper time. The integrals
 // of d and 1/d are the two lab light-cone coordinates, including at rest.
 const dmax=gamma*(1+vc),dc=(1+dmax)/2,da=(dmax-1)/2,rootD=Math.sqrt(dmax);
 function accelerated(q){
   const h=Math.PI*q,plus=duration*(dc*q-da*Math.sin(h)/Math.PI);
   const minus=duration*2*Math.atan2(rootD*Math.sin(h/2),Math.cos(h/2))/(Math.PI*rootD);
   const d=1+2*da*Math.sin(h/2)**2,g=(d+1/d)/2,w=(d-1/d)/2;
   return {dt:(plus+minus)/2,travel:(plus-minus)/2,g,v:w/g};
 }
 const match=accelerated(1),restOffset=.10,gapLab=restOffset/gamma;
 const zFinal=2.68,zStart=lap+zFinal-match.travel-uFinal*coast;
 const accelT=clockReference+(zStart+match.travel+gapLab)/vc-match.dt;
 const entry=[-1.82,.30,zStart],wide=[-17.8,10.2,-27],wideAim=[0,.4,-2];
 const facing=unit([1,-.145,0]),lens=88;
 const firstCross=launch+fps*(-lap+zStart-vc*(accelT-clockReference))/vc;
 const lastRay=PortalMotion.boost([1,...mul(incoming.axes[2],-1)],incoming.speed);
 const initialWorldDir=unit(mul(lastRay.slice(1),-1)),focusStart=add(startPoint,mul(initialWorldDir,4.8));
 // Lanes are (screen side, depth angle in the horizontal plane, start-frame offset).
 // A positive depth angle heads towards the far side of the floor.
 const exits={
   m0:[1,22,4],m1:[1,-39,0],'ground-clock-left':[-1,15,3],
   'ground-clock-right':[-1,-34,0],'incoming-lab-clock':[-1,39,7],returning:[1,-23,6]
 };
 const entries={
   m0:[1,19,2],m1:[-1,30,4],m2:[1,-23,0],m3:[-1,-20,3],
   loopClock:[-1,36,6],clock1:[1,38,4],sphere1:[-1,18,2],sphere2:[1,-33,7],
   sphere3:[-1,-41,5],box1:[1,9,1],box2:[-1,39,3],platformB:[-1,5,0],
   axisx:[1,-37,3],axisz:[-1,-19,5]
 };
 const wideF=unit(sub(wideAim,wide)),depthAxis=unit([wideF[0],0,wideF[2]]);
 const sideAxis=[-depthAxis[2],0,depthAxis[0]],tanHalf=Math.tan(66*Math.PI/360);
 const lanes=new Map();
 function shift(layout,outgoing,k,key){
   if(key==='ground')return zero;
   const id=(outgoing?'out:':'in:')+key;
   const [side,deg,stagger]=(outgoing?exits:entries)[key];
   if(!lanes.has(id)){
     const mouth=/^m(\d)$/.exec(key),object=layout.objects.find(o=>o.id===key);
     let q=mouth?layout.mouths[Number(mouth[1])].center:object?object.position:at(incoming.t);
     if(outgoing&&key==='m1'){
       // The moving B mouth is seen at its retarded event.
       const eyeTime=incoming.t+.181135123954*135;
       const rel=sub(add(B,mul(vel,eyeTime)),wide),rv=dot(rel,vel);
       const delay=dot(rel,rel)/(Math.sqrt(rv*rv+(1-dot(vel,vel))*dot(rel,rel))+rv);
       q=add(B,mul(vel,eyeTime-delay));
     }
     const angle=deg*Math.PI/180;
     const dir=add(mul(sideAxis,side*Math.cos(angle)),mul(depthAxis,Math.sin(angle)));
     const rel=sub(q,wide),radius=mouth?3.6:object?Math.hypot(...object.size):1.25;
     const margin=(radius+1.5)*Math.sqrt(1+tanHalf*tanHalf);
     const length=Math.max(6,(dot(rel,wideF)*tanHalf+margin-side*dot(rel,sideAxis))/
                                  (side*dot(dir,sideAxis)-tanHalf*dot(dir,wideF)));
     lanes.set(id,mul(dir,length));
   }
   const start=outgoing?155+stagger:225+stagger;
   const stop=outgoing?224:296+stagger;
   const u=outgoing?limit((k-start)/(stop-start)):1-limit((k-start)/(stop-start));
   return mul(lanes.get(id),u*u*(2.5-1.5*u));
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
 function trajectory(k){
   const tau=(k-launch)/fps;
   if(tau<=0)return {t:accelT+tau,travel:0,v:0,g:1};
   if(k>=matched){const coastTau=(k-matched)/fps;
     return {t:accelT+match.dt+gamma*coastTau,travel:match.travel+uFinal*coastTau,v:vc,g:gamma};
   }
   const z=accelerated(tau/duration);
   return {...z,t:accelT+z.dt};
 }
 const basis4=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]];
 function followLoop(k,z){
   const start=pose(entry,add(entry,facing),z.t,[0,0,z.v]);
   // Develop the longitudinal camera worldline through the same static pair as the cube.
   const r=geometry.advance4({chart:0,pair:0,q:entry},0,[Math.SQRT2,0,0,1],z.travel,basis4);
   if(!r.ok)throw Error('camera transport '+k+' '+r.reason);
   const transport=x=>[0,1,2,3].map(j=>x.reduce((a,b,i)=>a+b*r.vectors[i][j],0));
   start.state=r.state;start.U=transport(start.U);start.E=start.E.map(transport);
   start.coordinateTime=z.t+r.time-Math.SQRT2*z.travel;start.properTime=(k-303)/fps;
   return start;
 }
 function approach(k,t){
   const u=ramp(k,255,settle),one=1-u;
   const cp1=[-19.2,8.1,-17.0],cp2=add(entry,[-4.1,.8,-1.25]);
   const eye=wide.map((x,i)=>one**3*x+3*one*one*u*cp1[i]+3*one*u*u*cp2[i]+u**3*entry[i]);
   const sight=unit(mix(wideF,facing,ramp(k,264,settle)));
   return pose(eye,add(eye,sight),t);
 }
 window.returnFrame=k=>{
  const old=k<225;stage(k,old);
  let p,fov,t=0,speed=0,dz=0;
  if(old){
    p=pull(k);fov=mix(incoming.fov,66,ramp(k,9,127));
  }else{
    const z=trajectory(k);t=z.t;
    settings.rayMix=ramp(k,397,428);settings.rayMode=Number(k>=397);
    if(k<=settle){p=approach(k,t);fov=mix(66,lens,ramp(k,269,settle));}
    else if(k<=launch){p=pose(entry,add(entry,facing),t);fov=lens;}
    else{p=followLoop(k,z);fov=lens;speed=z.v;}
    p.properTime=(k-303)/fps;
  }
  view(p,fov,0,1920);ctx.drawImage(canvas,0,0);
  if(k<61){ctx.save();ctx.globalAlpha=1-ramp(k,6,61);panel(2206,endTime/24,endTime*.6/24);ctx.restore();}
  window.lastPoseInfo={k,t,eye:p.state.q,U:p.U,E:p.E,proper:p.properTime,reading:p.coordinateTime,dz,ray:settings.rayMix,lap,P,fov,restOffset,gamma,vc,position:loop.position,params:def.params};
  return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 window.auditTime=()=>{
   setScene(def);loaded='';window.lastStaged=false;
   if(!(firstCross>settle&&firstCross<launch)||Math.abs(gamma-3.20256307610174)>1e-10)throw Error('first pass');
   const boost=PortalMotion.boost(U0,loop.velocity),samples=[];
   for(const k of [firstCross,launch,(launch+matched)/2,matched,1100,1140,N-1]){
     const z=trajectory(k),p=followLoop(k,z);
     const offset=vc*(z.t-clockReference)-(zStart+z.travel);
     const gap=k<=firstCross+.001?offset+lap:offset;
     const event=z.t+z.v*gap/(1-z.v*vc);
     const c=geometry.advance4({chart:0,pair:0,q:loop.position},0,boost,event/gamma,[]);
     if(!c.ok)throw Error('clock propagation '+k);
     const vrel=(vc-z.v)/(1-z.v*vc);
     const ahead=gap/(z.g*(1-z.v*vc));
     if(k>=matched&&(Math.abs(ahead-restOffset)>1e-8||Math.abs(vrel)>1e-12||
         p.state.chart!==0||c.state.chart!==0||Math.abs(c.state.q[2]-p.state.q[2]-gamma*restOffset)>1e-7))
        throw Error('comoving offset '+JSON.stringify({k,ahead,p:p.state,c:c.state,restOffset,gamma}));
     samples.push({k,t:z.t,v:z.v,relative:vrel,contract:Math.sqrt((1-vrel)*(1+vrel)),ahead,eye:p.state.q,clock:c.state.q,chart:c.state.chart,clockTau:event/gamma});
   }
   const a=samples[3],b=samples[samples.length-1];
   if(Math.abs((b.k-a.k)/fps-(b.clockTau-a.clockTau))>1e-9)throw Error('proper rate');
   return {firstCross,settle,launch,matched,entry,aperture:geometry.R,sidePitchDeg:Math.asin(facing[1])*180/Math.PI,samples};
 };
 window.auditLanes=()=>{
   let dy=0;
   for(const [layout,outgoing,table] of [[oldLayout,true,exits],[newLayout,false,entries]]){
     for(const key of Object.keys(table))for(let k=105;k<=392;++k)
       dy=Math.max(dy,Math.abs(shift(layout,outgoing,k,key)[1]));
   }
   if(dy!==0)throw Error('vertical displacement '+dy);
   return {vertical:dy,depart:Object.keys(exits).length,arrive:Object.keys(entries).length};
 };
 return {frames:N,period:P,vc,accelT,zStart,nativeProps:def.objects.map(o=>o.id)};
};


