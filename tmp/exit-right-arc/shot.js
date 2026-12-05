window.startReturn=async function(scene,prior){
  cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
  const base=structuredClone(scene);
  Object.assign(base.settings,{doppler:true,colorShift:true,fogDistance:0,transferEnabled:false,budget:512});
  base.params={R:2,a:.3,h:.12};
  base.mouths=base.mouths.slice(0,2);
  base.mouths.forEach((m,i)=>{
    m.center=[i?3.75:-3.75,0,0];
    m.basis=i?[[-1,0,0],[0,1,0],[0,0,-1]]:[[1,0,0],[0,1,0],[0,0,1]];
  });
  base.objects=base.objects.filter(o=>o.id==='ground');
  const velocity=base.mouths[0].basis[2].map(component=>.25*component);
  const boosted=structuredClone(base);
  // Both centres lie at z=0, so this boost leaves their T=0 centres and clocks unchanged.
  for(const mouth of boosted.mouths) mouth.velocity=velocity.slice();
  const angularRate=19*Math.PI/180/665;
  const initialAngle=10*Math.PI/180+angularRate;
  const startEye=[14*Math.sin(initialAngle),2.05,14*Math.cos(initialAngle)];
  const startTime=6.24*(666-465)/60;
  const mouthB=boosted.mouths[1];
  // Match the centre event on the incoming past light cone at the edit.
  const retardedTime=startTime-Math.hypot(...startEye.map((x,i)=>x-mouthB.center[i]));
  const stop=PortalMotion.boost([retardedTime,...mouthB.center],velocity);
  mouthB.center=stop.slice(1);
  mouthB.clock=retardedTime-stop[0];
  mouthB.velocity=[0,0,0];

  const centreA=base.mouths[0].center;
  const relativeX=startEye[0]-centreA[0], relativeZ=startEye[2];
  const radius=Math.hypot(relativeX,relativeZ);
  const initialBearing=Math.atan2(relativeX,relativeZ);
  const cube=[-3.90,-.32,26.803453649];
  boosted.objects.push({id:'sweptCube',type:'box',name:'被扫过的立方体',chart:0,position:cube,velocity:[0,0,0],angles:[0,0,0],size:[.43,.43,.43],time:0,proper:0,style:0,color:[1,.59,.13]});
  setScene(boosted);
  const C=PortalStudioCore, restVelocity=[1,0,0,0];
  const bearing=initialBearing+angularRate*277;
  const initialEye=[centreA[0]+radius*Math.sin(bearing),2.05,radius*Math.cos(bearing)];
  const oldAim=[centreA[0]*.62,.28,0], oldForward=C.unit(C.sub(oldAim,initialEye));
  const origin=PortalMotion.boost([startTime+6.24*277/60,...initialEye],velocity);
  const startPos=origin.slice(1), dt=.104;
  const nextEye=[centreA[0]+radius*Math.sin(bearing+angularRate),2.05,radius*Math.cos(bearing+angularRate)];
  const nextEvent=PortalMotion.boost([startTime+6.24*278/60,...nextEye],velocity);
  const initialDrift=C.sub(nextEvent.slice(1),startPos);
  const parked=C.add(cube,[0,.78,3.6]);
  const approach=245, look=[0,-Math.sin(Math.PI/60),-Math.cos(Math.PI/60)];
  camera.reset({chart:0,pair:0,q:parked},look,[0,1,0]);
  const parkedAxes=C.snapshot(camera).E;
  const beginTime=origin[0]+approach*dt;
  const ease=u=>u*u*u*(10+u*(-15+6*u));
  // Align complete exit with the requested 09:51:36 edit.
  function exitPose(n){
    const time=origin[0]+dt*n+3.4*ease(Math.max(0,Math.min(1,(n-400)/218)));
    const result=geometry.advance4({chart:0,pair:0,q:parked},beginTime,restVelocity,time-beginTime,parkedAxes);
    if(!result.ok)throw Error('穿门失败 '+n);
    return {state:result.state,coordinateTime:result.time,U:result.k,E:result.vectors,mode:'static'};
  }
  const changeFrame=618;
  const departure=exitPose(changeFrame+1);
  if(departure.state.chart!==0)throw Error('转场开始时尚未出门');
  const phase=(frame,length)=>Math.min(1,Math.max(0,frame/length));
  function lookback(frame){
    const elapsedTime=frame*dt;
    const u=phase(frame,218), advance=ease(u);
    const side=ease(phase(frame,178));
    const rise=ease(phase(frame,196));
    // Match the incoming worldline tangent and ease to rest at the end.
    const carry=u*(1-u)**3*(1+3*u);
    const position=C.add(departure.state.q,[
      6.3*side,3.25*rise,-11.9*advance-.25*dt*218*carry
    ]);
    // Start tracking the cube during the pass. Gradually include B in the final composition.
    const observedTime=Math.min(frame,218)*dt;
    const cubeAhead=[3.6,-.32,departure.state.q[2]-3.6-.25*observedTime];
    const group=C.mix(cubeAhead,mouthB.center,.35*advance);
    const aim=C.add(group,[0,.65*(1-ease(phase(frame,86))),0]);
    const towards=C.unit(C.sub(aim,position));
    const forward=C.unit(C.mix(look,towards,ease(phase(frame,68))));
    camera.reset({chart:0,pair:0,q:position},forward,[0,1,0]);
    const pose=C.snapshot(camera);
    const settle=ease(phase(frame,100)),motion=[0,0,-.25*(1-settle)];
    pose.U=PortalMotion.boost(restVelocity,motion);
    pose.E=pose.E.map(axis=>PortalMotion.boost(axis,motion));
    pose.coordinateTime=departure.coordinateTime+elapsedTime;
    return pose;
  }
  const frameCount=873;
  window.returnFrame=k=>{
    const n=k+1,t=origin[0]+dt*n;
    let pose;
    if(n<approach){
      const u=n/approach,w=ease(u),carry=u*(1-u)**3*(1+3*u);
      const pos=C.add(C.mix(startPos,parked,w),C.mul(initialDrift,approach*carry));
      const derivative=30*u*u*(1-u)*(1-u);
      const carryDerivative=(1-u)**2*(1+2*u-15*u*u);
      const v=C.mul(C.add(C.mul(C.sub(parked,startPos),derivative/approach),C.mul(initialDrift,carryDerivative)),1/dt);
      const track=ease(Math.min(1,n/205));
      const targetDirection=C.unit(C.sub(cube,pos));
      const level=ease(Math.min(1,n/approach));
      const yaw=Math.atan2(targetDirection[0],-targetDirection[2]);
      const pitch=(1-level)*Math.asin(targetDirection[1])-level*Math.PI/60;
      const framed=[Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),-Math.cos(yaw)*Math.cos(pitch)];
      const forward=C.unit(C.mix(oldForward,framed,track));
      camera.reset({chart:0,pair:0,q:pos},forward,[0,1,0]);
      pose=C.snapshot(camera);
      const basisV=C.mix(velocity,v,ease(Math.min(1,n/40)));
      pose.U=PortalMotion.boost(restVelocity,basisV);pose.E=pose.E.map(axis=>PortalMotion.boost(axis,basisV));
      pose.coordinateTime=t;
    }else if(k<changeFrame){
      pose=exitPose(n);
    }else{
      pose=lookback(k-changeFrame);
    }
    pose.properTime=t;
    C.install(camera,pose);
    settings.fov=67+11*ease(Math.min(1,n/approach));
    draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
    window.frameDiagnostics={k,chart:pose.state.chart,pos:pose.state.q,U:pose.U};
    return canvas.toDataURL('image/jpeg',.975).split(',')[1];
  };
  return {frames:frameCount,firstFrame:34878,endExclusive:35751};
};
