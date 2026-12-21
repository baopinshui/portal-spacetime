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


 const replayKeys=[[161,1548],[198,1585],[258,1688],[281,1713],[306,1760],[353,1882],[380,1970],[410,2040],[437,2206]];
 return g=>{
   const s=animation(times,g),t=s<=enter?s:s>=sout?exit+(s-sout)/.6:mix(enter,exit,(s-enter)/(sout-enter));
   const p=s<330?pose(parked,add(parked,initialDir),s):follower(g,s);
   view(p,76+9*ramp(g,1740,1910),0,1920);
   ctx.drawImage(canvas,0,0);panel(1982,t/24,t*.6/24);
   return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
};

window.startReturn=function(source,setup,second=false){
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




 const first=1957,cut=250,join=376;
 const replay=second?null:prepareReplay(source,setup);
 const ss=animation(times,first),start=follower(first,ss),lp=sub(start.state.q,waiting);
 const prevS=animation(times,first-1),prev=follower(first-1,prevS);
 const t0=start.coordinateTime,lab0=exit+(ss-sout)/.6,lag=t0-lab0;
 const behind=[.94,.52,-3.15],duration=12.8,finish=320;
 const path=[lp,add(lp,mul(camV,duration/8)),add(lp,mul(camV,duration/4)),
             [-3.70,2.57,-.64],[-3.16,2.28,-1.76],[.15,1.39,-3.02],behind,behind,behind];
 const deriv=path.slice(1).map((q,i)=>mul(sub(q,path[i]),8/duration));
 function bezier(points,u){
   let row=points;
   while(row.length>1)row=row.slice(1).map((q,i)=>mix(row[i],q,u));
   return row[0];
 }
 const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const tangent=(v,n)=>unit(sub(v,mul(n,dot(v,n))));
 // The cube centre and its vertical tangent define a frame on the celestial sphere.
 // Both are transformed into the camera rest frame before the framing is applied.
 function cubeFrame(eye,speed){
   const n=unit(sub(waiting,eye)),v=mul(speed,-1);
   const light=PortalMotion.boost([1,...mul(n,-1)],v),axis=unit(mul(light.slice(1),-1));
   const dn=sub(up,mul(n,dot(up,n)));
   const dLight=PortalMotion.boost([0,...mul(dn,-1)],v);
   const vertical=tangent(mul(dLight.slice(1),-1),axis);
   return [mul(cross(vertical,axis),-1),vertical,axis];
 }
 const tanHalf=f=>Math.tan(f*Math.PI/360);
 function entrance(k){
   const p=follower(first+k,animation(times,first+k)),basis=p.E.map(e=>PortalMotion.boost(e,mul(camV,-1)).slice(1));
   const [,y,d]=cubeFrame(p.state.q,camV),c=basis.map(v=>dot(d,v)),b=basis.map(v=>dot(y,v));
   return [c[0]/(c[2]*tanHalf(85)),c[1]/(c[2]*tanHalf(85)),
           Math.atan2(c[1]*b[2]-c[2]*b[1],c[2]*b[0]-c[0]*b[2]),p.coordinateTime];
 }
 const now=entrance(0),last=entrance(-1),older=entrance(-2);
 const accel=now.map((v,i)=>i===2?wrap(v-last[i])-wrap(last[i]-older[i]):v-2*last[i]+older[i]);
 const rate=now.map((v,i)=>(i===2?wrap(v-last[i]):v-last[i])+.5*accel[i]);
 const integratedEase=u=>u**4*(2.5+u*(-3+u));
 const dt=rate[3],launch=66,cruise=(duration-dt*launch/2)/(finish-launch/2);
 const targetTime=animation(times,1548);
 // Keep the flyby speed at entry and allow more physical time for the turn behind the cube.
 // Differentiating this same clock controls the observer boost along the spatial path.
 const stretch=.65,begin=.21,width=.42;
 function pathTime(u){
   const t=(u-begin)/width;
   return duration*(u+stretch*(t<=0?0:t<1?width*integratedEase(t):u-begin-width/2));
 }
 function clockDelta(k){
   const t=k<launch?dt*k+(cruise-dt)*launch*integratedEase(k/launch):cruise*k-(cruise-dt)*launch/2;
   if(k<=finish)return t;
   const tail=animation([[-33,-1.7],[44,1.16],[80,2.8],[168,7.0],[252,11.1],[304,12.8],[335,23],[353,51],[join,targetTime-t0]],k);
   const coasting=pathTime(1)+(t-duration)*(1+stretch);
   return second?coasting:mix(coasting,tail,ramp(k,finish,357));
 }
 // Integrated speed ramps give a nearly uniform swing in the middle, with room to settle.
 function turn(k){
   const rise=72,fall=123,stop=finish,flatEnd=stop-fall,area=stop-(rise+fall)/2;
   if(k<rise)return rise*integratedEase(k/rise)/area;
   if(k<flatEnd)return (k-rise/2)/area;
   if(k>=stop)return 1;
   return 1-fall*integratedEase((stop-k)/fall)/area;
 }
 function carry(k,n,i){
   if(k>=n)return 0;
   const u=k/n;
   return (rate[i]*k*(1+3*u)+.5*accel[i]*k*k)*(1-u)**3;
 }
 const endBasis=pose(add(waiting,behind),add(add(waiting,behind),[-.17,-.09,1]),0).E.map(e=>e.slice(1));
 const [,endY,endD]=cubeFrame(add(waiting,behind),zero);
 const dc=endBasis.map(v=>dot(v,endD)),yc=endBasis.map(v=>dot(v,endY));
 const endX=dc[0]/dc[2]/tanHalf(76),endYpos=dc[1]/dc[2]/tanHalf(76);
 const endAngle=Math.atan2(dc[1]*yc[2]-dc[2]*yc[1],dc[2]*yc[0]-dc[0]*yc[2]);
 function framing(k,fov){
   const settle=115,c=1-ramp(k,0,settle);
   const x=(now[0]*c+endX*ramp(k,125,finish)+carry(k,settle,0))*tanHalf(fov), y=(now[1]*c+endYpos*ramp(k,125,finish)+carry(k,settle,1))*tanHalf(fov);
   const a=now[2]+wrap(endAngle-now[2])*turn(k)+carry(k,72,2);
   const axis=unit([x,y,1]),vertical=tangent([Math.cos(a),-Math.sin(a),0],axis);
   return [cross(vertical,axis),vertical,axis];
 }
 function raw(k){
   const time=clockDelta(k),u=k>=finish?1:time/duration,elapsed=k>=finish?time+(k===finish?pathTime(1)-duration:0):pathTime(u);
   const eye=add(waiting,bezier(path,u)),speed=mul(bezier(deriv,u),1/(1+stretch*ramp(u,begin,begin+width)));
   const fov=85-37*ramp(k,0,158)+28*ramp(k,150,270);
   const world=cubeFrame(eye,speed),screen=framing(k,fov);
   const axes=[0,1,2].map(i=>add(add(mul(world[0],screen[0][i]),mul(world[1],screen[1][i])),mul(world[2],screen[2][i])));
   return {eye,axes,speed,fov,elapsed,lab:t0+elapsed-lag*(1-ease(u))};
 }
 // Average nearby positions in space and orientations on their local orthogonal frame.
 // The kernel opens continuously from the matched incoming camera, and reaches past the stop.
 const kernel=Array.from({length:31},(_,j)=>{const x=(j-15)/15;return [x,(1-x*x)**3];});
 const norm=kernel.reduce((a,p)=>a+p[1],0);
 function smooth(k){
   const h=48*Math.tanh(k/48)*(1-ramp(k,350,join));
   if(h===0)return raw(k);
   let eye=[0,0,0],f=[0,0,0],y=[0,0,0],fov=0,elapsed=0,lab=0;
   for(const [v,w0] of kernel){
     if(!w0)continue;
     const a=raw(k+h*v),w=w0/norm;
     eye=add(eye,mul(a.eye,w));f=add(f,mul(a.axes[2],w));y=add(y,mul(a.axes[1],w));
     fov+=w*a.fov;elapsed+=w*a.elapsed;lab+=w*a.lab;
   }
   f=unit(f);y=tangent(y,f);
   return {eye,axes:[unit(cross(f,y)),y,f],fov,elapsed,lab};
 }
 function arc(k){
   const a=smooth(k),{eye,fov,elapsed,lab}=a;let axes=a.axes;
   let speed=a.speed;
   if(!speed){const lo=smooth(k-.02),hi=smooth(k+.02);speed=mul(sub(hi.eye,lo.eye),1/(hi.elapsed-lo.elapsed));}
   if(!second && k>207){
     const w=ramp(k,207,264),world=cubeFrame(eye,speed),screen=framing(k,fov);
     const target=[0,1,2].map(i=>add(add(mul(world[0],screen[0][i]),mul(world[1],screen[1][i])),mul(world[2],screen[2][i])));
     const f=unit(mix(axes[2],target[2],w)),y=tangent(mix(axes[1],target[1],w),f);
     axes=[cross(f,y),y,f];
   }
   const p={...start,state:{...start.state,q:eye},coordinateTime:t0+elapsed,properTime:t0+elapsed,
            U:PortalMotion.boost(U0,speed),E:axes.map(axis=>PortalMotion.boost([0,...axis],speed))};
   if(window.auditCamera)return {k,axes,fov,speed,eye,elapsed,lab};
   view(p,fov,0,1920);ctx.drawImage(canvas,0,0);panel(first,lab/24,lab*.6/24);
   return film.toDataURL('image/jpeg',.965).split(',')[1];
 }
 if(second)return arc;
 const nextArc=window.startReturn(source,setup,true);
 window.returnFrame=k=>{
   if(k<0){
     const g=k+first,s=animation(times,g),p=follower(g,s),lab=exit+(s-sout)/.6;
     view(p,76+9*ramp(g,1740,1910),0,1920);ctx.drawImage(canvas,0,0);
     panel(g,lab/24,lab*.6/24);return film.toDataURL('image/jpeg',.965).split(',')[1];
   }
   if(k<join)return arc(k);
   const n=k-join,rise=36,fast=3.45,orbit=2.55,change=91,span=32;
   const blend=Math.min(1,Math.max(0,(n-change)/span));
   const distance=fast*(n<rise?rise*integratedEase(n/rise):n-rise/2)
     +(orbit-fast)*(span*integratedEase(blend)+Math.max(0,n-change-span));
   const g=1548+distance;
   if(g>=first)return nextArc(g-first);
   return replay(g);
 };
 return {now,rate};
};
