window.startSweep=function(source){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
 setScene(source.scene);Object.assign(settings,{debug:0,rayMix:1,rayMode:1,budget:512});
 const C=PortalStudioCore,{unit,dot,mix,add,sub,mul}=C,start=source.camera,rad=Math.PI/180;
 const v=start.U.slice(1).map(x=>x/start.U[0]),undo=v.map(x=>-x);
 const [r0,u0,f0]=start.E.map(e=>unit(PortalMotion.boost(e,undo).slice(1)));
 const yaw0=Math.atan2(f0[0],f0[2]),pitch0=Math.asin(f0[1]),roll0=Math.atan2(r0[1],u0[1]);
 const clamp=t=>Math.max(0,Math.min(1,t)),smooth=t=>t*t*t*(10+t*(-15+6*t));
 const ease=(k,a,b)=>smooth(clamp((k-a)/(b-a)));
 const brakeFrames=39,rapid=Math.atanh(v[2]),survey=-86*rad,yawEnd=69*rad;
 const sx=Math.cos(yawEnd),sz=Math.sin(yawEnd),perch=[8.85,1.74,-.72];
 const rightShift=1.10;
 const origin=add(perch,[sz*9.55+sx*rightShift,-perch[1]-3.5,sx*9.55-sz*rightShift]);
 const pivot=[.05,2.64,-.60];
 const poleAim=add(origin,[sx*pivot[0]-sz*pivot[2],1.60,-sz*pivot[0]-sx*pivot[2]]);
 function brake(q){
  const duration=brakeFrames/60,t=Math.min(duration,Math.max(0,q));
  const nodes=[.18343464249565,.525532409916329,.796666477413627,.960289856497536];
  const weights=[.362683783378362,.313706645877887,.222381034453375,.101228536290376];
  let dt=0,dz=0;
  for(let j=0;j<4;j++)for(let i=0;i<4;i++)for(const sign of [-1,1]){
   const x=t*(j+.5+sign*nodes[i]/2)/4,eta=rapid*(1-smooth(x/duration)),w=t*weights[i]/8;
   dt+=w*Math.cosh(eta);dz+=w*Math.sinh(eta);
  }
  return {dt:dt+Math.max(0,q-duration),dz,beta:Math.tanh(rapid*(1-smooth(t/duration)))};
 }
 function pose(k){
  if(k===-1)return {p:start,fov:source.fov};
  const tau=(k+1)/60,b=brake(tau),z=add(start.state.q,[0,0,b.dz]);
  const s=ease(k,brakeFrames-1,206),eye=mix(z,perch,s);
  eye[1]+=.33*Math.sin(Math.PI*s)**2;
  // Ease out of the survey as the turn begins; the camera keeps a little
  // translational drift while the apparatus comes into view.
  const turn=ease(k,135,349),slide=ease(k,172,383),dolly=ease(k,345,599);
  eye[0]+=(.17*slide+.13*dolly)*sz;eye[2]+=(.17*slide+.13*dolly)*sx;
  const [dx,dy,dz]=sub(poleAim,eye);
  const poleYaw=Math.atan2(dx,dz),polePitch=Math.atan2(dy,Math.hypot(dx,dz));
  const yaw=yaw0+(survey-yaw0)*ease(k,15,157)+(poleYaw-survey)*turn;
  const pitch=pitch0+(-.235-pitch0)*ease(k,17,161)+(polePitch+.235)*turn;
  const roll=roll0*(1-ease(k,4,139));
  const cr=Math.cos(roll),sr=Math.sin(roll),cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
  const f=[sy*cp,sp,cy*cp],right=[cy,0,-sy],up=[-sy*sp,cp,-cy*sp];
  const r=add(mul(right,cr),mul(up,sr)),u=add(mul(up,cr),mul(right,-sr));
  const speed=[0,0,b.beta],p={state:{chart:0,pair:0,q:eye},mode:b.beta===0?'static':'free',
   U:PortalMotion.boost([1,0,0,0],speed),E:[r,u,f].map(x=>PortalMotion.boost([0,...x],speed)),
   properTime:start.properTime+tau,coordinateTime:start.coordinateTime+b.dt};
  const fov=source.fov+17*ease(k,12,156)-23*ease(k,175,378)-.7*dolly;
  return {p,fov};
 }
 const lever=2.72,exit=[-1.98,1.50,.04],beta=.47;
 const exitNormal=[-Math.sin(beta),0,Math.cos(beta)],omega=.0074,ramp=36;
 const color=source.scene.objects.find(o=>o.id==='box1').color;
 // The integral of smoothstep ramps the motor to a constant angular speed.
 function angular(k){
  const d=Math.max(0,k-349),t=Math.min(d/ramp,1);
  return -34*rad+omega*(ramp*t**3*(1-.5*t)+Math.max(0,d-ramp));
 }
 const bearing=4*rad,stationary=add(pivot,[2.68*Math.cos(bearing),-.08,2.68*Math.sin(bearing)]);
 const entry=t=>add(pivot,[lever*Math.cos(t),0,lever*Math.sin(t)]);
 function rotateY(a,p){const [x,y,z]=p,c=Math.cos(a),s=Math.sin(a);return [c*x+s*z,y,-s*x+c*z];}
 function mapped(p,t){
  const a=rotateY(t,p);return rotateY(-beta,[-a[0],a[1],-a[2]]);
 }
 function exitCenter(k){const theta=angular(k);return add(exit,mapped(sub(stationary,entry(theta)),theta));}
 const half=.36;
 let split=349;
 while(true){
  const t=angular(split),normal=[-Math.sin(t),0,Math.cos(t)];
  if(dot(sub(stationary,entry(t)),normal)<-half*(Math.abs(normal[0])+Math.abs(normal[2])))break;
  split++;
 }
 const born=exitCenter(split),axis=[pivot[0],born[1],pivot[2]],radius=sub(born,axis);
 const speed=2.68*omega,straightSpeeds=[.91*speed, .46*speed];
 function branch(j,dt){
  if(j===2)return add(axis,rotateY(omega*dt,radius));
  return add(born,mul(exitNormal,straightSpeeds[j]*dt));
 }
 const basis=[[1,0,0],[0,1,0],[0,0,1]];
 function setup(k){
  const theta=angular(k),dt=Math.max(0,k-split),fade=ease(k,split,split+15);
  const centers=[],axes=[],trail=[];
  for(let j=0;j<3;j++){
   centers.push(...(dt>0?branch(j,dt):exitCenter(k)));
   // Continue the exit image's rotation through the instant of separation.
   const cubeAngle=j===1?theta:Math.min(theta,angular(split));
   for(const e of basis)axes.push(...mapped(e,cubeAngle));
  }
  for(const j of [0,2])for(let i=0;i<=24;i++)trail.push(...branch(j,dt*i/24));
  window.sweepSetup=k<121?null:[['uCSOrigin','uniform3fv',origin],['uCSXZ','uniform2fv',[sx,sz]],
   ['uCSAxis','uniform2fv',[Math.cos(theta),Math.sin(theta)]],['uCSA','uniform3fv',entry(theta)],
   ['uCSExit','uniform3fv',exit],['uCSExitAxis','uniform2fv',[Math.cos(beta),Math.sin(beta)]],
   ['uCSColor','uniform3fv',color],['uCSC','uniform3fv',stationary],['uCSAnim','uniform2fv',[dt,fade]],
   ['uCSGhost[0]','uniform3fv',centers],['uCSAxes[0]','uniform3fv',axes],['uCSTrail[0]','uniform3fv',trail]];
 }
 const film=document.createElement('canvas');film.width=1920;film.height=1080;const ctx=film.getContext('2d');
 window.sweepFrame=k=>{const {p,fov}=pose(k);setup(k);C.install(camera,p);settings.fov=fov;
  draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);ctx.drawImage(canvas,0,0);
  return film.toDataURL('image/jpeg',.965).split(',')[1];};
 const contact=k=>{const t=angular(k);return dot(sub(stationary,entry(t)),[-Math.sin(t),0,Math.cos(t)]);};
 const samples=[-1,0,38,120,166,275,348,396,split,544,639].map(k=>{
  const {p,fov}=pose(k);return {k,eye:p.state.q,observer:p.U,fov,signedDistance:contact(k)};});
 let linearError=0,orbitError=0,angularError=0;
 for(let k=split;k<639;k++){
  const dt=k-split;
  for(let j=0;j<2;j++)linearError=Math.max(linearError,Math.hypot(...sub(sub(branch(j,dt+1),branch(j,dt)),mul(exitNormal,straightSpeeds[j]))));
  orbitError=Math.max(orbitError,Math.abs(Math.hypot(...sub(branch(2,dt),axis))-Math.hypot(...radius)),Math.abs(branch(2,dt)[1]-born[1]));
  angularError=Math.max(angularError,Math.abs(angular(k+1)-angular(k)-omega));
 }
 if(contact(349)<=.5||Math.max(linearError,orbitError,angularError)>1e-10)throw Error('sweep geometry');
 let aimError=0,spinError=0;
 for(let k=349;k<=639;k++){
  const {p}=pose(k);
  const towards=unit(sub(poleAim,p.state.q)),forward=p.E[2].slice(1);
  aimError=Math.max(aimError,Math.hypot(...sub(towards,forward)));
  if(k<=split)continue;
  setup(k);const axes=window.sweepSetup.find(u=>u[0]==='uCSAxes[0]')[2],spinningX=axes.slice(9,12);
  setup(k-1);const last=window.sweepSetup.find(u=>u[0]==='uCSAxes[0]')[2].slice(9,12);
  spinError=Math.max(spinError,Math.hypot(...sub(spinningX,rotateY(omega,last))));
 }
 if(Math.max(aimError,spinError)>1e-10)throw Error('framing or spin direction');
 return {poleAim,rightShift,aimError,spinError,split,samples,speeds:straightSpeeds.map(x=>x*60),omega:omega*60,linearError,orbitError,angularError};
};
