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
 const origin=add(perch,[sz*9.55,-perch[1]-3.435,sx*9.55]);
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
  const turn=ease(k,141,363),slide=ease(k,172,383),dolly=ease(k,345,599);
  eye[0]+=(.17*slide+.13*dolly)*sz;eye[2]+=(.17*slide+.13*dolly)*sx;
  const yaw=yaw0+(survey-yaw0)*ease(k,15,157)+(yawEnd-survey)*turn;
  const pitch=pitch0+(-.235-pitch0)*ease(k,17,161)+(-.413+.235)*turn-.014*dolly;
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
 const pivot=[.05,2.64,-.60],lever=2.72,exit=[-2.42,1.50,.04],beta=-.12;
 const angular=k=>(-34+75*ease(k,350,548))*rad;
 const bearing=4*rad,stationary=[pivot[0]+2.68*Math.cos(bearing),2.56,pivot[2]+2.68*Math.sin(bearing)];
 const entry=t=>add(pivot,[lever*Math.cos(t),0,lever*Math.sin(t)]);
 function rotateY(a,p){const [x,y,z]=p,c=Math.cos(a),s=Math.sin(a);return [c*x+s*z,y,-s*x+c*z];}
 function rotateX(a,p){const [x,y,z]=p,c=Math.cos(a),s=Math.sin(a);return [x,c*y-s*z,s*y+c*z];}
 function rotateZ(a,p){const [x,y,z]=p,c=Math.cos(a),s=Math.sin(a);return [c*x-s*y,s*x+c*y,z];}
 function mapped(p,t){
  const a=rotateY(t,p);return rotateY(-beta,[-a[0],a[1],-a[2]]);
 }
 function exitCenter(k){const theta=angular(k);return add(exit,mapped(sub(stationary,entry(theta)),theta));}
 let split=350;while(angular(split)<15*rad)split++;
 const finish=626,span=finish-split,born=exitCenter(split),vel=mul(sub(exitCenter(split+.05),exitCenter(split-.05)),10);
 const ends=[[-3.12,.98,3.00],[-1.19,1.18,3.26],[1.87,1.43,2.18]];
 function branch(j,t){
  t=clamp(t);const w=1-t,bend=16*t*t*w*w;
  // All candidates leave the portal with the same initial tangent. The
  // branch shapes then separate into the three proposed outcomes.
  const p=born.map((x,i)=>x*(1-t*t*(3-2*t))+ends[j][i]*t*t*(3-2*t)+vel[i]*span*t*w*w);
  if(j===1){
   p[0]+=.44*bend*Math.sin(2*Math.PI*1.48*t);
   p[1]+=.40*bend*Math.cos(2*Math.PI*1.48*t);
  }else if(j===2){p[2]+=1.24*bend;p[1]-=.16*bend;}
  return p;
 }
 const basis=[[1,0,0],[0,1,0],[0,0,1]];
 function setup(k){
  const theta=angular(k),t=clamp((k-split)/span),f=ease(k,split,split+18);
  const centers=[],axes=[],trail=[];
  for(let j=0;j<3;j++){
   const g=t>0?branch(j,t):exitCenter(k);centers.push(...g);
   const twist=t*t*(3-2*t);
   for(const e of basis){
    let a=mapped(e,t>0?angular(split):theta);
    if(j===0)a=rotateY(-.2*twist,a);
    if(j===1)a=rotateZ(3.4*Math.PI*twist,rotateX(1.6*Math.PI*twist,a));
    if(j===2)a=rotateY(-1.65*twist,rotateZ(.72*twist,a));
    axes.push(...a);
   }
   for(let i=0;i<=24;i++)trail.push(...branch(j,t*i/24));
  }
  window.sweepSetup=k<121?null:[['uCSOrigin','uniform3fv',origin],['uCSXZ','uniform2fv',[sx,sz]],
   ['uCSAxis','uniform2fv',[Math.cos(theta),Math.sin(theta)]],['uCSA','uniform3fv',entry(theta)],
   ['uCSC','uniform3fv',stationary],['uCSAnim','uniform4fv',[t,f,0,0]],['uCSGhost[0]','uniform3fv',centers],
   ['uCSAxes[0]','uniform3fv',axes],['uCSTrail[0]','uniform3fv',trail]];
 }
 const film=document.createElement('canvas');film.width=1920;film.height=1080;const ctx=film.getContext('2d');
 window.sweepFrame=k=>{const {p,fov}=pose(k);setup(k);C.install(camera,p);settings.fov=fov;
  draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);ctx.drawImage(canvas,0,0);
  return film.toDataURL('image/jpeg',.965).split(',')[1];};
 const contact=k=>{const t=angular(k);return dot(sub(stationary,entry(t)),[-Math.sin(t),0,Math.cos(t)]);};
 const samples=[-1,0,38,120,166,275,348,396,split,544,639].map(k=>{
  const {p,fov}=pose(k);return {k,eye:p.state.q,observer:p.U,fov,signedDistance:contact(k)};});
 if(contact(349)<=.5||contact(split)>=-.45||Math.hypot(...sub(branch(0,0),branch(2,0)))>1e-12)throw Error('sweep geometry');
 return {split,ends,samples};
};
