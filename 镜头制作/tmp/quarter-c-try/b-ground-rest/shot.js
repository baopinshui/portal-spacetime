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
  setScene(boosted);
  const centreA=base.mouths[0].center;
  const relativeX=startEye[0]-centreA[0], relativeZ=startEye[2];
  const radius=Math.hypot(relativeX,relativeZ);
  const initialBearing=Math.atan2(relativeX,relativeZ);
  const frameCount=278;
  window.returnFrame=k=>{
    const bearing=initialBearing+angularRate*k;
    const eye=[centreA[0]+radius*Math.sin(bearing),2.05,radius*Math.cos(bearing)];
    // Reframe towards A gently, preserving the incoming direction at the cut.
    const u=k/(frameCount-1),pan=u*u*(3-2*u);
    const aim=[centreA[0]*.62*pan,.28,0];
    camera.reset({chart:0,pair:0,q:eye},aim.map((x,i)=>x-eye[i]),[0,1,0]);
    const time=startTime+6.24*k/60;
    const event=PortalMotion.boost([time,...eye],velocity);
    const pose=PortalStudioCore.snapshot(camera);
    pose.state.q=event.slice(1);pose.coordinateTime=event[0];pose.properTime=time;
    pose.U=PortalMotion.boost(pose.U,velocity);
    pose.E=pose.E.map(axis=>PortalMotion.boost(axis,velocity));
    PortalStudioCore.install(camera,pose);
    settings.fov=63+4*pan;
    draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
    window.frameDiagnostics={k,eye,bGroundZ:mouthB.center[2]};
    return canvas.toDataURL('image/jpeg',.975).split(',')[1];
  };
  return {frames:frameCount,firstFrame:34600,endExclusive:34878};
};
