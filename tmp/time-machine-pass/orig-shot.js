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
  p.state.q=add(add(B,[0,0,-beta*t]),[q[0],q[1],q[2]/h+beta*Math.hypot(...q)*(1-launch)]);p.coordinateTime=t;p.properTime=.6*t;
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
 function tag(x,y,prefix,color){
  ctx.save();ctx.strokeStyle=color;ctx.lineWidth=2.7;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x,y-24);ctx.stroke();
  const bx=Math.min(1680,Math.max(42,x-111)),by=y-77;ctx.fillStyle='rgba(17,23,32,.82)';ctx.fillRect(bx,by,221,51);
  symbol(bx+10,by+34,prefix[0],color);ctx.font='29px Cambria Math';ctx.fillStyle='white';ctx.fillText('=',bx+62,by+33);symbol(bx+90,by+34,prefix[1],color);ctx.font='28px Cambria Math';ctx.fillStyle='white';ctx.fillText('= 0',bx+145,by+33);ctx.restore();
 }
 function lens(cameraPose,x,y,side,pair,col){
  const cx=x+side*93,cy=y-119,rr=79;
  C.install(camera,cameraPose);settings.fov=47;draw({rect:[0,0,220,220],origin:[0,0],size:[220,220]},true);
  const lensCanvas=document.createElement('canvas');lensCanvas.width=220;lensCanvas.height=220;
  lensCanvas.getContext('2d').drawImage(canvas,0,860,220,220,0,0,220,220);
  ctx.strokeStyle=col;ctx.lineWidth=3;ctx.beginPath();ctx.arc(x,y,11,0,2*Math.PI);ctx.stroke();
  ctx.beginPath();ctx.moveTo(x,y-11);ctx.lineTo(cx,cy);ctx.stroke();
  ctx.save();ctx.beginPath();ctx.arc(cx,cy,rr,0,2*Math.PI);ctx.clip();ctx.drawImage(lensCanvas,cx-rr,cy-rr,2*rr,2*rr);ctx.restore();
  ctx.beginPath();ctx.arc(cx,cy,rr,0,2*Math.PI);ctx.stroke();
  tag(cx,cy-rr,pair,col);
 }
 function panelName(x,y,name,col){
  ctx.fillStyle='rgba(17,23,32,.77)';ctx.fillRect(x-80,y-35,160,52);
  ctx.fillStyle=col;ctx.font='bold 27px Microsoft YaHei';ctx.textAlign='center';ctx.fillText(name,x,y);ctx.textAlign='left';
 }
 window.returnFrame=k=>{
  const s=animation(times,k),p0=overhead(k);let labels,edge=0,lp,rp,fov=57;
  if(k<619){
   load(k<34?'live':'still');
   const u=ramp(k,476,621),local=bLocal(621),dest=add(B,local);
   const q=add(mix(p0.state.q,dest,u),[-17*Math.sin(Math.PI*u),8*Math.sin(Math.PI*u),0]);
   const aim=mix(k<476?mix(startAim,farAim,ramp(k,0,320)):farAim,B,u);
   const p=pose(q,aim,0);view(p,fov,0,1920);labels=p;
  }else{
   load('live');
   const boost=ramp(k,619,667),b=bPose(k,s,boost),split=ramp(k,698,784)*(1-ramp(k,1358,1450));
   edge=Math.round(960*split);
   if(edge>0){
    lp=aPose(k,s);C.install(camera,lp);settings.fov=53;draw({rect:[0,0,edge,1080],origin:[edge-960,0],size:[960,1080]},true);
   }
   if(k<1360)rp=b;
   else if(k<1550){
    const u=ramp(k,1360,1548),q=mix(b.state.q,parked,u);
    const d=unit(mix(unit(mul(bLocal(k),-1)),initialDir,u));
    rp=pose(q,add(q,d),s,[0,0,-Math.tanh((1-u)*Math.atanh(beta))]);
   }else if(s<330)rp=pose(parked,add(parked,initialDir),s);
   else rp=follower(k,s);
   fov=57+19*ramp(k,1370,1560)+9*ramp(k,1740,1910);
   view(rp,(edge===0?fov:2*Math.atan(Math.tan(fov*Math.PI/360)*(1920-edge)/1920)*180/Math.PI+15*split),edge,1920-edge);
  }
  ctx.drawImage(canvas,0,0);
  if(edge>0){ctx.fillStyle='#e4eeef';ctx.fillRect(edge-2,0,4,1080);}
  const titleAlpha=ramp(k,760,800)*(1-ramp(k,1335,1380));
  if(titleAlpha){ctx.save();ctx.globalAlpha=titleAlpha;panelName(490,109,'A 门外直视',leftCol);panelName(1475,109,'透过 B 门',rightCol);ctx.restore();}
  const zeroAlpha=ramp(k,246,300)*(1-ramp(k,479,519));
  if(zeroAlpha&&labels){ctx.save();ctx.globalAlpha=zeroAlpha;for(const [pos,pair,c,side,viewPose] of [[A,['aa','ab'],leftCol,1,aPose(710,0)],[B,['bb','ba'],rightCol,-1,pose(add(B,[2,1,8]),B,0)]]){const xy=project(labels,pos,57);lens(viewPose,xy[0],xy[1],side,pair,c);}ctx.restore();}
  const world=s<=enter?s:s>=sout?exit+(s-sout)/.6:mix(enter,exit,(s-enter)/(sout-enter));
  panel(k,world/24,world*.6/24);
  window.frameDiagnostics={s,world,edge,cameraFly,fly,sfly};
  return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 return {frames:2207,fly,cameraFly,sfly};
};

