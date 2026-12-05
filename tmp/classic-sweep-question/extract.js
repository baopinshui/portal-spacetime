window.startRoll=function(source,secondParity){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
 const C=PortalStudioCore,{unit,mix}=C,start=source.camera,v=start.U.slice(1).map(a=>a/start.U[0]);
 const base=structuredClone(source.scene),exitBasis=structuredClone(base.mouths[3].basis);
 const axes=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],fps=60,switchFrame=200,last=594;
 const ease=(k,a,b)=>{const u=Math.max(0,Math.min(1,(k-a)/(b-a)));return u*u*u*(10+u*(-15+6*u));};
 const roll=k=>36*ease(k,switchFrame,552);
 const cube=base.objects.find(o=>o.id==='loopClock'),originalClock=structuredClone(cube);
 let clockAtSwitch=null;
 let clockExits=[];
 let loaded='';
 function stage(parity,angle,k){
  // Calibrate the material axes on the co-moving slice. Once the nearest
  // clock has cleared a mouth, its exterior orientation is inertial.
  const correction=k===undefined||parity!=='preserve'?0:clockExits.reduce((sum,exit)=>
   sum+(roll(exit)-angle)*ease(k,exit-12,exit+12),0);
  const key=[parity,angle,correction].join('/');if(key===loaded)return;
  const t=angle*Math.PI/180,c=Math.cos(t),s=Math.sin(t),[x,y,z]=exitBasis;
  base.mouths[3].basis=[x.map((a,i)=>c*a+s*y[i]),y.map((a,i)=>c*a-s*x[i]),z.slice()];
  if(parity==='preserve'&&clockAtSwitch){
    Object.assign(cube,clockAtSwitch);
    const a=correction*Math.PI/180,cs=Math.cos(a),sn=Math.sin(a);
    cube.basis=clockAtSwitch.basis.map(([x,y,z])=>[cs*x-sn*y,sn*x+cs*y,z]);
  }
  else {Object.assign(cube,originalClock);if(!originalClock.basis)delete cube.basis;}
  base.mouths[2].gluing=PortalGluing.normalize({handedness:parity});setScene(base);
  settings.rayMix=1;settings.rayMode=1;settings.debug=0;loaded=key;
 }
 function propagate(seed,seconds){
  const r=geometry.advance4(seed.state,seed.time,seed.U,seconds,seed.axes);
  if(!r.ok)throw Error('camera transport '+seconds+' '+r.reason);
  return {state:r.state,time:r.time,U:r.k,axes:r.vectors};
 }
 const seed={state:start.state,time:start.coordinateTime,U:start.U,axes};
 stage('flip',0);
 // Carry the clock's actual material axes and reading through the topology
 // change; the new roll must not be applied retroactively to earlier laps.
 const switchTime=start.coordinateTime+start.U[0]*switchFrame/fps;
 const midpoint=Math.round((switchTime-cube.time)*v[2]/source.lap);
 const midpointDelta=midpoint*source.lap/v[2],wf=ClockWorldlines.makeInitial(cube);
 const m=geometry.advance4({chart:0,pair:0,q:cube.position},cube.time,wf.U,midpointDelta/wf.U[0],wf.E);
 if(!m.ok||m.state.chart!==0||Math.hypot(...m.state.q)>1e-7)throw Error('clock midpoint');
 clockAtSwitch={time:m.time,proper:cube.proper+midpointDelta/wf.U[0],basis:m.vectors.map(e=>PortalMotion.boost(e,v.map(x=>-x)).slice(1))};
 const halfPass=source.scene.mouths[2].center[2]-source.scene.params.a+Math.PI*source.scene.params.h;
 const simultaneity=start.U[3]*source.gap;
 for(let i=0;;i++){
  const event=clockAtSwitch.time+(halfPass+i*source.lap)/v[2];
  const k=(event-start.coordinateTime-simultaneity)/start.U[0]*fps-1;
  if(k>last+12)break;
  if(k>=switchFrame)clockExits.push(k);
 }
 const paths=[];
 for(let k=-1;k<switchFrame;k++)paths[k+1]=propagate(seed,(k+1)/fps);
 const anchor=paths[switchFrame];
 // Only the exit mouth rolls. Its transverse frame is sampled on the exit
 // event and then parallel transported through the exterior.
 const firstExitDistance=source.scene.mouths[2].center[2]-source.scene.params.a-start.state.q[2]+Math.PI*source.scene.params.h;
 const exitFrame=(firstExitDistance+source.lap)/start.U[3]*fps-1;
 stage(secondParity,roll(exitFrame));
 for(let k=switchFrame;k<=last;k++)paths[k+1]=propagate(anchor,(k+1-switchFrame)/fps);
 const xy=start.state.q.slice(0,2),g=start.U[0];
 function sample(k){
  const tau=(k+1)/fps,pth=paths[k+1];
  // In the next exterior chart the X axis is reflected. Aim at the two
  // actual arrowheads and their shared origin on this developed floor.
  const u=Math.max(0,Math.min(1,(k-164)/104));
  const lookFrame=k<=268?k-104*u**4*(2.5+u*(-3+u)):216;
  const z=start.state.q[2]+start.U[3]*(lookFrame+1)/fps-source.lap;
  const toward=(x,s)=>unit([-x-xy[0],-3.10-xy[1],(s-z)/g]);
  const floor=unit(mix(mix(toward(5.55,.15),toward(.15,5.65),.53),toward(.22,.22),.30));
  const down=unit(mix(source.sight,floor,ease(k,-1,152)));
  const forward=unit([.115,-.053,1]);
  const a=ease(k,switchFrame,405);
  const sight=unit(mix(down,forward,a));
  const fov=source.fov+(70-source.fov)*ease(k,switchFrame,446);
  camera.reset(start.state,sight,[0,1,0]);const p=C.snapshot(camera);
  function transport(e){return [0,1,2,3].map(j=>e.reduce((sum,h,i)=>sum+h*pth.axes[i][j],0));}
  p.state=pth.state;p.U=pth.U;p.E=p.E.map(e=>transport(PortalMotion.boost(e,v)));
  p.coordinateTime=pth.time;p.properTime=start.properTime+tau;p.mode='free';
  return {p,fov,sight};
 }
 const film=document.createElement('canvas'),maskCanvas=document.createElement('canvas');
 for(const c of [film,maskCanvas]){c.width=1920;c.height=1080;}
 const ctx=film.getContext('2d',{willReadFrequently:true}),mask=maskCanvas.getContext('2d',{willReadFrequently:true});
 const view=()=>draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);
 const pulses={193:.23,194:.23,197:.51,198:.77,199:.94,200:1,201:.86,202:.66,205:.42,206:.32,209:.17};
 const colors=[[15,240,252],[254,36,143],[126,243,68],[251,178,39],[104,53,248]];
 function hash(x){x=Math.imul(x^123157,1597334677);return ((x^x>>>15)>>>0)/4294967296;}
 function glitch(k,amount){
  settings.debug=61;view();mask.drawImage(canvas,0,0);settings.debug=0;
  const w=1920,h=1080,m=mask.getImageData(0,0,w,h).data,img=ctx.getImageData(0,0,w,h),dst=img.data,src=new Uint8ClampedArray(dst);
  let area=0,changed=0;
  for(let y=0;y<h;y++){const seed=Math.floor(y/14)*823+Math.floor((k-181)/2)*1897,r=hash(seed);
   const dx=Math.round((hash(seed+13)-.5)*99*amount),split=Math.round((5+hash(seed+2)*21)*amount);
   for(let x=0;x<w;x++){const i=4*(y*w+x);if(m[i]!==255||m[i+1]!==255||m[i+2]!==255)continue;area++;
    const salt=seed+Math.floor(x/54)*157,offset=Math.max(split,Math.min(w-1-split,x+(r<.65?dx:0)));
    const opacity=hash(salt+4)>.64&&r<.76?amount*(.57+.26*hash(salt+77)):(y%14<2?amount*.32:0);
    const color=colors[Math.floor(hash(salt+3)*colors.length)];
    for(let c=0;c<3;c++)dst[i+c]=src[4*(y*w+offset+(1-c)*split)+c]*(1-opacity)+color[c]*opacity;
    if(Math.abs(dst[i]-src[i])+Math.abs(dst[i+1]-src[i+1])+Math.abs(dst[i+2]-src[i+2])>18)changed++;
   }}
  ctx.putImageData(img,0,0);window.maskStats={k,area,changed};
 }
 window.rollFrame=k=>{
  stage(k<switchFrame?'flip':secondParity,roll(k),k);
  const {p,fov}=sample(k);window.lastShot={scene:structuredClone(base),camera:p,fov,lap:source.lap,gap:source.gap};C.install(camera,p);settings.fov=fov;settings.debug=0;
  view();ctx.drawImage(canvas,0,0);if(secondParity==='preserve'&&pulses[k])glitch(k,pulses[k]);
  return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 function map(parity,angle,laps){
  stage(parity,angle);
  const r=geometry.advance4({chart:0,pair:0,q:[0,0,0]},0,[Math.SQRT2,0,0,1],source.lap*laps,axes);
  if(!r.ok||r.state.chart!==0)throw Error('loop test');
  const x=r.vectors[1],y=r.vectors[2];return {det:x[1]*y[2]-x[2]*y[1],degrees:Math.atan2(x[2],x[1])*180/Math.PI};
 }
 const transform=[map('flip',0,1),map(secondParity,36,1),map(secondParity,36,2)];
 if(Math.abs(transform[0].det+1)>1e-7||secondParity==='preserve'&&(Math.abs(transform[1].det-1)>1e-7||Math.abs(Math.abs(transform[1].degrees)-36)>1e-6||Math.abs(transform[2].degrees-2*transform[1].degrees)>1e-6))throw Error('roll or parity '+JSON.stringify(transform));
 const samples=[];
 for(const k of [-1,0,63,82,125,199,200,280,380,395,500,last]){
  const {p,fov,sight}=sample(k);samples.push({k,eye:p.state,U:p.U,t:p.coordinateTime,sight,fov,angle:roll(k)});
 }
 return {transform,exitFrame,samples};
};
