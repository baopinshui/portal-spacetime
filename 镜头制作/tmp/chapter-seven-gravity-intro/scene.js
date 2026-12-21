window.stageGravityPair=async function(){
  cancelAnimationFrame(raf);paused=true;
  const initial=getState(),mouths=structuredClone(initial.mouths);
  const a=mouths[0].center.slice(),span=4*initial.params.R;
  const floor=initial.objects.find(o=>o.id==='ground');
  a[1]=floor.position[1]+geometry.B+.02;
  mouths[0].center=a.slice();
  mouths[0].basis=[[1,0,0],[0,0,-1],[0,1,0]];
  mouths[1].center=[a[0],a[1]+span,a[2]];
  mouths[1].basis=[[1,0,0],[0,0,1],[0,-1,0]];
  const eye=[a[0]-7.4,a[1]+4.6,a[2]+14.5],target=[a[0],a[1]+span*.50,a[2]];
  const direction=target.map((n,i)=>n-eye[i]),forward=direction.map(v=>v/Math.hypot(...direction));
  const pose={mode:'static',state:{chart:0,pair:0,q:eye},forward,up:[0,1,0],coordinateTime:0,properTime:0};
  const scene={params:initial.params,mouths,objects:initial.objects,settings:{...initial.settings,fov:67},camera:pose};
  studioTransition=true;
  try{setScene(scene);}finally{studioTransition=false;}
  await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;
  const view={rect:[0,0,1920,1080],size:[1920,1080],origin:[0,0]};
  studioExportSize=[1920,1080];resize();draw(view,true);
  const film=document.createElement('canvas');film.width=1920;film.height=1080;
  film.getContext('2d',{alpha:false}).drawImage(canvas,0,0);
  const live=getState();
  if(JSON.stringify(live.mouths.slice(2))!==JSON.stringify(initial.mouths.slice(2)))throw Error('Second pair changed');
  const ray=geometry.advance({chart:0,pair:0,q:[a[0],a[1]+1.0,a[2]]},[0,-1,0],2.0);
  return {scene,renderer:live.render.renderer,ray:{state:ray.state,dir:ray.dir},image:film.toDataURL('image/png').split(',')[1]};
};
