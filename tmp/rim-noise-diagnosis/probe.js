window.rimProbe=(data,kind)=>{
 cancelAnimationFrame(raf); paused=true;
 const snap=data.landing, fourth=kind==='fourth',W=fourth?1544:1920,H=fourth?736:1080;
 studioExportSize=[W,H];resize();
 let scene=structuredClone(fourth?data.base:snap.scene);
 if(fourth){
  const n=183,t=n*.124,v=.22,az=-.46+.00142*n;
  scene.objects=scene.objects.filter(o=>o.id==='ground');scene.mouths=scene.mouths.slice(0,2);
  scene.params={R:2,a:.3,h:.12};scene.mouths.forEach((m,i)=>{m.center=[i?-3.4:3.4,0,0];m.basis=[[-1,0,0],[0,1,0],[0,0,-1]];m.clock=0;m.velocity=[0,0,v];});
  Object.assign(scene.settings,{colorShift:true,doppler:true,fogDistance:0,transferEnabled:false,budget:512});
  setScene(scene);const z=v*(t-14.2),eye=[Math.sin(az)*12,8.5,z-Math.cos(az)*12];
  camera.reset({chart:0,pair:0,q:eye},[-eye[0],.04-eye[1],z-eye[2]],[0,1,0]);camera.coordinateTime=t;camera.properTime=t;
  settings.fov=65;
 }else{
  setScene(scene);const p=structuredClone(snap.camera),sample=data.orbit.frames[33],f=sample.forward;
  const x=PortalStudioCore.unit([-f[2],0,f[0]]),y=PortalStudioCore.unit([f[1]*x[2], f[2]*x[0]-f[0]*x[2],-f[1]*x[0]]).map(v=>-v);
  p.state.q=sample.eye;p.E=[x,y,f].map(v=>[0,...v]);p.coordinateTime-=21/60;p.properTime-=21/60;
  PortalStudioCore.install(camera,p);Object.assign(settings,{fov:69,rayMix:1,rayMode:1,budget:512});
 }
 const originalStep=settings.step;
 window.rimImage=(debug,scale=1,step=1,budget=512)=>{
  settings.debug=debug; settings.step=originalStep*step;settings.budget=budget;
  studioExportSize=[W*scale,H*scale];resize();
  draw({rect:[0,0,W*scale,H*scale],origin:[0,0],size:[W*scale,H*scale]},true);
  return canvas.toDataURL('image/png').split(',')[1];
 };
 return {camera:getState().camera,settings:getState().settings,mouths:scene.mouths,width:W,height:H};
};
