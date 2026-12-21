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


 const first=1982,cut=2207-first,join=cut+161;
 const S0=animation(times,first),start=follower(first,S0),E0=start.state.q;
 const look0=unit(PortalMotion.boost(start.E[2],mul(camV,-1)).slice(1));
 const restSight=(eye,vel)=>unit(mul(PortalMotion.boost([1,...mul(unit(sub(waiting,eye)),-1)],mul(vel,-1)).slice(1),-1));
 const yaw=d=>Math.atan2(d[0],d[2]),pitch=d=>Math.asin(d[1]),wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
 const sight0=restSight(E0,camV),offsetYaw=wrap(yaw(look0)-yaw(sight0)),offsetPitch=pitch(look0)-pitch(sight0);
 const t0=exit+(S0-sout)/.6,deltaClock=start.coordinateTime-t0;
 const a0=Math.atan2(E0[0]-waiting[0],E0[2]-waiting[2]),a1=Math.atan2(parked[0]-waiting[0],parked[2]-waiting[2]);
 const arc=a1-a0,r0=Math.hypot(E0[0]-waiting[0],E0[2]-waiting[2]),r1=Math.hypot(parked[0]-waiting[0],parked[2]-waiting[2]);
 const screenRoll=[-0.0,0.00037081,0.00073131,0.00106301,0.00134269,0.00154937,0.00167376,0.0017254,0.00172624,0.00168921,0.00160164,0.00143083,0.00114281,0.00071463,0.00013282,-0.00061417,-0.00153968,-0.00265507,-0.00396329,-0.00545565,-0.00711208,-0.00890196,-0.01078512,-0.01271699,-0.01466157,-0.01660478,-0.01854775,-0.02047011,-0.02228576,-0.02383788,-0.0249645,-0.02560374,-0.02584739,-0.02587927,-0.0258316,-0.02563866,-0.02494356,-0.02310941,-0.01939628,-0.01325617,-0.00453052,0.00661338,0.01991098,0.03517713,0.05232447,0.0712716,0.09186639,0.11390838,0.1372321,0.16174943,0.18739397,0.21399314,0.24114249,0.26816704,0.29422961,0.31856924,0.34074752,0.36076895,0.37904928,0.39627768,0.41319057,0.43024539,0.44725206,0.46323211,0.47686406,0.48735726,0.49491689,0.50032914,0.50429172,0.50725246,0.50963562,0.51192189,0.51446879,0.5173453,0.5203764,0.52332745,0.52603659,0.52841309,0.53039485,0.53195933,0.53315302,0.53406972,0.53479419,0.53536548,0.53576504,0.53590878,0.53565083,0.53481985,0.533281,0.53100209,0.52811098,0.52491306,0.52181353,0.51914624,0.51701716,0.51526935,0.51356571,0.51153753,0.50897081,0.50594481,0.50276303,0.49967987,0.49670201,0.49367287,0.49048648,0.48715983,0.48372486,0.48011718,0.47622669,0.47206946,0.46785322,0.46382039,0.46004827,0.45643031,0.45281867,0.44915134,0.44545826,0.44178169,0.43811711,0.43443084,0.43070696,0.42695815,0.42320525,0.41946137,0.41572447,0.41197121,0.40816327,0.40426395,0.40023656,0.39603274,0.39163055,0.38711669,0.38269002,0.37852116,0.37459633,0.37072,0.36668514,0.36245136,0.35816079,0.35398542,0.34998745,0.34614157,0.34245273,0.33899609,0.33581414,0.33278747,0.32966558,0.32627352,0.32266309,0.31902698,0.31549638,0.31204937,0.30857757,0.30499342,0.30126973,0.29741006,0.29343188,0.28940386,0.28547042,0.28179103,0.27842894,0.27529307,0.27219702,0.26899737,0.26569486,0.26241584,0.25930769,0.25644547,0.2538146,0.25135767,0.24901821,0.24674161,0.24446497,0.24213726,0.23975412,0.23736242,0.23502108,0.23275114,0.23052592,0.22831229,0.22611486,0.22397379,0.22192573,0.21997012,0.21806623,0.21615585,0.21419091,0.21215015,0.21004182,0.2078928,0.20572456,0.20353136,0.20128751,0.19898282,0.19664215,0.19430289,0.19198487,0.1896916,0.18742641,0.18519203,0.18298102,0.18077851,0.17857204,0.17635432,0.17412489,0.17189787,0.16970261,0.16756507,0.16548397,0.16342666,0.16135153,0.15923881,0.15710248,0.15497463,0.15288083,0.15082816,0.14880667,0.14679582,0.14477587,0.14274286,0.14071548,0.13872315,0.13678225,0.13488233,0.13299816,0.13111734,0.12925127,0.12741726,0.12561936,0.12385207,0.12211114,0.12039095,0.11868018,0.11697207,0.11527622,0.11361219,0.11199239,0.1104139,0.10886438,0.10733193,0.10581053,0.10430039,0.1028086,0.10135097,0.09994801,0.09861116,0.09732811,0.09606139,0.09476558,0.09341172,0.09199984,0.09055113,0.08909323,0.08765362,0.08625829,0.08492526,0.08365354,0.08241877,0.08118517,0.07992909,0.07865507,0.07738999,0.07616027,0.07496985,0.07379489,0.07259837,0.07135309,0.07005565,0.06872103,0.06736575,0.06600119,0.0646436,0.06332119,0.06206213,0.06087682,0.05975427,0.05867193,0.05760578,0.05653698,0.05545698,0.0543681,0.05327748,0.05219056,0.05111066,0.05004087,0.04898257,0.04793289,0.04688589,0.04583701,0.0447864,0.04373843,0.04269842,0.04166962,0.04065258,0.03964621,0.03864841,0.03765594,0.03666494,0.03567376,0.03468612,0.03371039,0.03275398,0.031819,0.03090429,0.03001022,0.02914029,0.02829839,0.02748559,0.02669982,0.02593805,0.02519794,0.02447711,0.02377178,0.02307722,0.02238958,0.02170706,0.02102991,0.02035963,0.01969818,0.01904685,0.01840501,0.0177695,0.01713689,0.01650731,0.01588511,0.0152747,0.01467634,0.01408708,0.01350386,0.01292525,0.01235234,0.01179015,0.01124731,0.01073198,0.0102467,0.00978688,0.00934363,0.00890857,0.00847805,0.00805472,0.0076451,0.0072547,0.00688392,0.00652805,0.00618104,0.0058397,0.00550469,0.00517813,0.00486062,0.00455142,0.00425121,0.00396431,0.00369682,0.0034512,0.00322205,0.0029981,0.00276996,0.00253775,0.00231096,0.0021002,0.0019093,0.00173548,0.00157484,0.00142582,0.00128859,0.00116282,0.00104709,0.00094024,0.00084254,0.00075535,0.00067971,0.00061568,0.00056201,0.00051573,0.00047246,0.0004277,0.00037865,0.00032509,0.00026905,0.00021377,0.00016239,0.00011703,7.841e-05,4.634e-05,2.035e-05,0.0];
 window.returnFrame=k=>{
   const track=ramp(k,0,92),move=.72*ramp(k,0,190)+.28*ramp(k,12,353),brake=ramp(k,20,244);
   const angle=a0+arc*move,r=mix(r0,r1,move)+.80*Math.sin(Math.PI*move);
   const orbitalEye=add(waiting,[Math.sin(angle)*r,mix(E0[1]-waiting[1],parked[1]-waiting[1],move)+.2*Math.sin(Math.PI*move),Math.cos(angle)*r]);
   const blend=ramp(k,0,48),incomingS=animation(times,first+Math.min(48,k));
   const incoming=follower(first+Math.min(48,k),incomingS);
   const eye=mix(incoming.state.q,orbitalEye,blend);
   const speed=mul(unit(camV),Math.tanh((1-brake)*Math.atanh(beta)));
   const sight=restSight(eye,speed),az=yaw(sight)+(1-track)*offsetYaw,el=pitch(sight)+(1-track)*offsetPitch;
   const dir=[Math.cos(el)*Math.sin(az),Math.sin(el),Math.cos(el)*Math.cos(az)];
   const aim=unit(mix(unit(PortalMotion.boost(incoming.E[2],mul(camV,-1)).slice(1)),unit(mix(dir,initialDir,ramp(k,260,385))),blend));
   const t=animation([[0,t0],[36,t0+.21],[90,t0+4.6],[155,t0+18],[225,t0+31],[338,304],[join,animation(times,1548)]],k);
   const p=pose(eye,add(eye,aim),mix(incoming.coordinateTime,t+deltaClock*(1-move),blend),speed);
   const roll=screenRoll[k],cs=Math.cos(roll),sn=Math.sin(roll),[rAxis,uAxis]=p.E;
   p.E[0]=rAxis.map((q,i)=>q*cs+uAxis[i]*sn);
   p.E[1]=uAxis.map((q,i)=>q*cs-rAxis[i]*sn);
   view(p,mix(85,57+19*ramp(1548,1370,1560),move),0,1920);
   ctx.drawImage(canvas,0,0);const lab=mix(exit+(incomingS-sout)/.6,t,blend);panel(1982,lab/24,lab*.6/24);
   return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 return {E0,waiting,r0,arc,offsetYaw,offsetPitch,t0};
};


