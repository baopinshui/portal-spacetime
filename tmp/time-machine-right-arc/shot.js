function prepareReplay(source,setup){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
 const C=PortalStudioCore,{add,sub,mul,mix,unit,dot}=C, W=ClockWorldlines;
 const vel=[0,0,-.8],zero=[0,0,0],U0=[1,0,0,0],up=[0,1,0],beta=.8;
 const scene=structuredClone(setup);delete scene.camera;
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
 const parked=add(waiting,[0,.41,-2.55]),initialDir=unit([0,-.41/2.55,1]);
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
  ctx.save();ctx.globalAlpha=alpha;ctx.fillStyle='rgba(17,23,32,.77)';ctx.fillRect(49,43,238,185);
  const rows=[['BB',tb,rightCol],['AA',ta,leftCol],['AB',ta,leftCol],['BA',tb,rightCol]];
  rows.forEach(([key,num,col],i)=>{const y=80+i*42;symbol(65,y,key.toLowerCase(),col);ctx.fillStyle='white';ctx.font='29px Cambria Math, Georgia';ctx.fillText('= '+num.toFixed(2)+' s',123,y);});ctx.restore();
 }


 const replayKeys=[[161,1548],[198,1585],[258,1688],[281,1713],[306,1760],[353,1882],[380,1970],[410,2040],[437,2206]];
 return k=>{
   const g=animation(replayKeys,k),s=animation(times,g),t=s<=enter?s:s>=sout?exit+(s-sout)/.6:mix(enter,exit,(s-enter)/(sout-enter));
   const p=s<330?pose(parked,add(parked,initialDir),s):follower(g,s);
   view(p,61+24*ramp(k,235,345),0,1920);
   ctx.drawImage(canvas,0,0);panel(1982,t/24,t*.6/24);
   return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
};

window.startReturn=function(source,setup){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
 const C=PortalStudioCore,{add,sub,mul,mix,unit,dot}=C, W=ClockWorldlines;
 const vel=[0,0,-.8],zero=[0,0,0],U0=[1,0,0,0],up=[0,1,0],beta=.8;
 const scene=structuredClone(setup);delete scene.camera;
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
  ctx.save();ctx.globalAlpha=alpha;ctx.fillStyle='rgba(17,23,32,.77)';ctx.fillRect(49,43,238,185);
  const rows=[['BB',tb,rightCol],['AA',ta,leftCol],['AB',ta,leftCol],['BA',tb,rightCol]];
  rows.forEach(([key,num,col],i)=>{const y=80+i*42;symbol(65,y,key.toLowerCase(),col);ctx.fillStyle='white';ctx.font='29px Cambria Math, Georgia';ctx.fillText('= '+num.toFixed(2)+' s',123,y);});ctx.restore();
 }




 const first=1957,cut=250,join=cut+161;
 const replay=prepareReplay(source,setup);
 const ss=animation(times,first),start=follower(first,ss),lp=sub(start.state.q,waiting);
 const prevS=animation(times,first-1),prev=follower(first-1,prevS);
 const t0=start.coordinateTime,lab0=exit+(ss-sout)/.6,lag=t0-lab0;
 const behind=[0,.41,-2.55],bend=2.8,duration=12.8;
 const upper=[-2.39,2.52,-.04],vu=[-.21,-.10,-.27],au=[.11,-.022,-.04];
 function quintic(a,b,va,vb,aa,ab,span){
   const h=span/5,h2=span*span/20;
   const pts=[a,add(a,mul(va,h)),add(add(a,mul(va,2*h)),mul(aa,h2)),
              add(sub(b,mul(vb,2*h)),mul(ab,h2)),sub(b,mul(vb,h)),b];
   return [pts,pts.slice(1).map((v,i)=>mul(sub(v,pts[i]),1/h))];
 }
 const firstLeg=quintic(lp,upper,camV,vu,zero,au,bend);
 const backLeg=quintic(upper,behind,vu,zero,au,zero,duration-bend);
 function bezier(points,u){let row=points;while(row.length>1)row=row.slice(1).map((v,i)=>mix(row[i],v,u));return row[0];}
 const restRay=(q,eye,speed)=>unit(mul(PortalMotion.boost([1,...mul(unit(sub(q,eye)),-1)],mul(speed,-1)).slice(1),-1));
 const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
 function vertical(p,speed){
   const ax=p.E.map(e=>PortalMotion.boost(e,mul(speed,-1)).slice(1));
   const uv=q=>{const v=restRay(q,p.state.q,speed);return [dot(v,ax[0])/dot(v,ax[2]),-dot(v,ax[1])/dot(v,ax[2])];};
   const a=uv(add(waiting,[0,-.33,0])),b=uv(add(waiting,[0,.33,0]));return Math.atan2(b[1]-a[1],b[0]-a[0]);
 }
 const tilt0=vertical(start,camV),tiltRate=wrap(tilt0-vertical(prev,camV)),endTilt=-Math.PI/2;
 const dt=t0-prev.coordinateTime;
 const targetTime=animation(times,1548);
 // Cubic Hermite over the first 43 frames retains the prior shot's measured time derivative.
 function clockDelta(k){
   if(k<44){const u=k/44,T=1.16;return u*u*(3-2*u)*T+44*(u*(1-u)**2*dt+u*u*(u-1)*(2/(77/2.86+36/1.64)));}
   return animation([[-33,-1.7],[44,1.16],[80,2.8],[168,7.0],[252,11.1],[304,12.8],[337,21],[375,48],[join,targetTime-t0]],k);

 }
 window.returnFrame=k=>{
   if(k>=join)return replay(k-cut);
   const elapsed=clockDelta(k),u=Math.min(1,elapsed/duration);
   const leg=elapsed<bend?firstLeg:backLeg,v=elapsed<bend?elapsed/bend:Math.min(1,(elapsed-bend)/(duration-bend));
   const eye=add(waiting,bezier(leg[0],v)),speed=bezier(leg[1],v);
   const aimPoint=add(waiting,[0,.19*Math.sin(Math.PI*u),0]);
   const follow=unit(PortalMotion.boost(follower(first+Math.min(k,48),animation(times,first+Math.min(k,48))).E[2],mul(camV,-1)).slice(1));
   const aim=unit(mix(follow,restRay(aimPoint,eye,speed),ramp(k,0,84)));
   const p=pose(eye,add(eye,aim),t0+elapsed,speed);
   const tilt=vertical(p,speed);
   const target=tilt0+wrap(endTilt-tilt0)*ease(u)+tiltRate*k*Math.exp(-k/22);
   const roll=wrap(target-tilt),cs=Math.cos(roll),sn=Math.sin(roll),[r,y]=p.E;
   p.E[0]=r.map((q,i)=>cs*q+sn*y[i]);p.E[1]=y.map((q,i)=>cs*q-sn*r[i]);
   const axes=p.E.map(e=>PortalMotion.boost(e,mul(speed,-1)).slice(1)),xs=[],ys=[];
   for(const x of [-.54,.54]) for(const y of [-.54,.54]) for(const z of [-.54,.54]){
     const ray=restRay(add(waiting,[x,y,z]),eye,speed),depth=dot(ray,axes[2]);
     xs.push(dot(ray,axes[0])/depth);ys.push(dot(ray,axes[1])/depth);
   }
   const fill=Math.max((Math.max(...xs)-Math.min(...xs))/.96,(Math.max(...ys)-Math.min(...ys))/(.79*2*1080/1920));
   const framed=2*Math.atan(fill)*180/Math.PI;
   const fov=mix(mix(85,framed,ramp(k,0,87)),61,ramp(k,245,304));
   view(p,fov,0,1920);ctx.drawImage(canvas,0,0);
   const lab=t0+elapsed-lag*(1-ease(u));panel(first,lab/24,lab*.6/24);
   window.arcInfo={k,u,rel:sub(eye,waiting),speed};
   return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 return {lp,camV,tilt0:tilt0*180/Math.PI,tiltRate:tiltRate*180/Math.PI,dt,upper,behind};
};
