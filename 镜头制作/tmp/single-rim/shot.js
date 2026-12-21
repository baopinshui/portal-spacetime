window.buildRimShot = function (previous) {
  cancelAnimationFrame(raf);
  paused = true;
  studioExportSize = [1920,1080];
  resize();
  const C=PortalStudioCore, g=geometry;
  const fps=60, count=968, duration=count/fps, mid=duration/2;
  const scene=C.clone(previous.scene);
  const last=previous.timeline.shots.at(-1).cameras[0];
  const origin=last.path.at(-1).position;
  const direction=g.worldVector(0,[0,0,-1]), up=g.worldVector(0,[0,1,0]);
  camera.reset({chart:0,pair:0,q:origin},direction,up);
  const priorTime=previous.timeline.shots.reduce((t,shot)=>t+shot.duration,0);
  camera.coordinateTime=scene.camera.coordinateTime+priorTime;
  camera.properTime=scene.camera.properTime+priorTime;
  scene.camera=C.snapshot(camera);
  const outside=g.localPoint(0,origin,camera.coordinateTime)[2]-scene.params.a;
  const distance=2*(outside+g.L);
  const ramp=1.4, slow=.45, shoulders=1.15, plateau=1.0;
  const slowWeight=plateau+shoulders;
  const cruise=(distance-slow*slowWeight)/(duration-ramp-slowWeight);
  const speeds=[
    [0,0],[ramp,cruise],[mid-plateau/2-shoulders,cruise],
    [mid-plateau/2,slow],[mid+plateau/2,slow],
    [mid+plateau/2+shoulders,cruise],[duration-ramp,cruise],[duration,0]
  ];
  const spec={id:'observer',mode:'static',fov:last.fov,
    controls:speeds.map(([t,speed])=>({t,velocity:[0,0,speed]}))};
  const straight=C.cameraTrack(scene.camera,spec,g,duration);
  const events=[], gaze=[];
  let old=0;
  for(let n=0;n<=count;n++){
    const t=n/fps,s=straight.sample(t),q=s.state.q;
    if(old!==s.state.chart){events.push({n,from:old,to:s.state.chart});old=s.state.chart;}
    let remaining;
    if(s.state.chart===0){
      const after=t>mid;
      const local=g.localPoint(after?1:0,q,s.coordinateTime);
      remaining=(after?-1:1)*(Math.abs(local[2])-scene.params.a+g.L);
    }else{
      remaining=-q[2];
    }
    // The side edge is one radius from the centreline. Use the transported
    // camera's horizontal axis so the same side stays in view through the throat.
    const towardsEdge=Math.atan2(scene.params.R,remaining)*180/Math.PI;
    const enter=C.ease(t/3.1),leave=C.ease((t-(duration-3.2))/3.2);
    const yaw=-C.mix(enter*towardsEdge,180,leave);
    if(n%2===0||n===count)gaze.push({t,angles:[yaw,0,0],ease:'linear'});
  }
  if(events.length!==2||events[0].to!==1||events[1].to!==0)throw Error(JSON.stringify(events));
  spec.viewRotation=gaze;
  const timeline={fps,width:1920,height:1080,shots:[{id:'从 A 门直行，越过门框后回望 B 门',duration,kind:'physics',camera:spec,diagram:{visible:false}}]};
  const doc={version:'portal-studio-1',scene,timeline};
  portalStudio.load(doc);portalStudio.exporting=true;portalStudio.clean(true);resizePending=true;
  return {events,doc};
};
