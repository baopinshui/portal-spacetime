window.startOrbit = async function (priorImage, previous) {
  cancelAnimationFrame(raf);
  paused = true;
  studioExportSize = [1920,1080];
  resize();
  const track=previous.timeline.shots[0], baseCamera=structuredClone(previous.scene.camera);
  const end=PortalStudioCore.cameraTrack(baseCamera,track.camera,geometry,track.duration).end();
  baseCamera.state.q=geometry.worldPoint(0,[0,0,6.3],end.coordinateTime);
  baseCamera.coordinateTime=end.coordinateTime+503/60;
  baseCamera.properTime=baseCamera.coordinateTime;
  const replay=PortalStudioCore.cameraTrack(baseCamera,track.camera,geometry,track.duration);
  const clock0=replay.sample(967/60).coordinateTime+(1628+572)/60;
  const before = {...params};
  if(before.R!==2 || before.a!==0.3) throw Error('Unexpected v3.3 defaults');
  setParameters({R:before.R, a:2*before.a, h:0},false);
  const g=geometry, R=g.R, a=g.a, frames=759;
  const plate=new Image();
  plate.src='data:image/jpeg;base64,'+priorImage;
  await plate.decode();
  const output=document.createElement('canvas');
  output.width=1920;output.height=1080;
  const ctx=output.getContext('2d');
  const clip=t=>Math.max(0,Math.min(1,t));
  const ease=t=>{t=clip(t);return t*t*t*(10+t*(-15+6*t));};
  const mix=(a,b,t)=>a+(b-a)*t;
  const tRamp=.12;
  // Integral of a cubic velocity ramp, joined to a constant angular speed.
  function lap(t){
    if(t<=0)return 0;if(t>=1)return 1;
    if(t>0.5)return 1-lap(1-t);
    if(t<tRamp){const u=t/tRamp;return tRamp*(u*u*u-.5*u**4)/(1-tRamp);}
    return (t-.5*tRamp)/(1-tRamp);
  }
  const first=-95*Math.PI/180, join=92;
  window.orbitFrame=n=>{
    const theta=first+2*Math.PI*lap(clip((n-join)/(frames-1-join)));
    const enter=ease(n/join);
    const x=mix(1.5356483306089768,R+R*Math.cos(theta),enter);
    const z=mix(-3.3040338089234513,a+R*Math.sin(theta),enter);
    const side=theta>Math.PI?1:0, handed=side?-1:1;
    const map=v=>g.worldVector(side,g.gluingVector(side,[v[0],v[1],handed*v[2]]));
    const aim=theta+Math.PI;
    const yaw=mix(65*Math.PI/180,aim,enter);
    const fx=Math.cos(yaw),fz=Math.sin(yaw);
    const local=[x,0,side?2*a-z:z], time=clock0+n/60;
    const state={chart:0,pair:0,q:g.worldPoint(side,g.gluingVector(side,local),time)};
    const clearance=Math.hypot(Math.max(0,Math.abs(x)-R),local[2])-a;
    if(clearance < -1e-8) throw Error('Inside excised region: '+n);
    const rad=Math.hypot(x-R,z-a);
    if(n>=join && Math.abs(rad-R)>1e-9) throw Error('Camera radius drift');
    PortalStudioCore.install(camera,{state,mode:'static',coordinateTime:time,properTime:time,
      U:[1,0,0,0],E:[map([-fz,0,fx]),map([0,1,0]),map([fx,0,fz])].map(v=>[0,...v])});
    const opening=ease(n/67),w=Math.round(960+960*opening);
    const focal=mix(480/Math.tan(97*Math.PI/360),960/Math.tan(97*Math.PI/360),ease(n/join));
    settings.fov=2*Math.atan(.5*w/focal)*180/Math.PI;
    draw({rect:[0,0,w,1080],origin:[0,0],size:[w,1080]},true);
    ctx.drawImage(canvas,0,0,w,1080,0,0,w,1080);
    if(n<20){ctx.globalAlpha=1-ease(n/20);ctx.drawImage(plate,0,0,960,1080,0,0,w,1080);ctx.globalAlpha=1;}
    if(w<1920){
      ctx.drawImage(plate,960,0,1920-w,1080,w,0,1920-w,1080);
      ctx.fillStyle='#f4f4ef';ctx.fillRect(w-2,0,4,1080);
    }
    window.frameDiagnostics={n,theta,side,rad,clearance,x,z:local[2],fov:settings.fov};
    return output.toDataURL('image/jpeg',.973).split(',')[1];
  };
  return {R,a,h:g.h,frames};
};
