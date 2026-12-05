window.startChiral=function(initial){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
 const C=PortalStudioCore;
 
const FPS=60, brakeEnd=24/FPS, outside=149/FPS, leave=291/FPS, inside=414/FPS, matched=478/FPS;
 const gap=2.05,out=[-4,1.35,.3],lapIndex=5;
 const gamma=w=>Math.hypot(1,...w), S=s=>s*s*s*(10+s*(-15+6*s));
 const fraction=(time,a,b)=>Math.max(0,Math.min(1,(time-a)/(b-a)));
 const select=(time,a,b)=>S(fraction(time,a,b));
 const rapid95=Math.atanh(.95),rapid80=Math.atanh(.8);
 // A boost changes only along the line of flight. The two travelling shots select
 // static worldlines separately, so relocating the camera never tilts simultaneity.
 function boostArc(time,duration,from,to){
  const q=Math.max(0,Math.min(time,duration)),rapidity=t=>from+(to-from)*S(t/duration);
  const nodes=[.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363];
  const weights=[.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763];
  let dt=0,dz=0;
  for(let j=0;j<4;j++)for(let i=0;i<4;i++)for(const sign of [-1,1]){
   const t=q*(j+.5+sign*nodes[i]/2)/4,z=rapidity(t),weight=q*weights[i]/8;
   dt+=weight*Math.cosh(z);dz+=weight*Math.sinh(z);
  }
  return {dt,dz,w:Math.sinh(rapidity(q))};
 }
 const brake=boostArc(brakeEnd,brakeEnd,rapid95,0),accel=boostArc(matched-inside,matched-inside,0,rapid80);
 const travelStart=[initial.eye[0],initial.eye[1],initial.eye[2]+brake.dz];
 const atRestTime=t=>initial.t+brake.dt+t-brakeEnd;
 const tb=atRestTime(outside)+.12,te=tb+1.03,u0=Math.sinh(rapid95),u1=Math.sinh(rapid80),g0=initial.U[0],g1=5/3;
 const ac=(u1-u0)/(te-tb);
 function body(t){
  if(t<=tb)return {s:.95*t,tau:t/g0,v:.95};
  const dt=Math.min(t,te)-tb,w=u0+ac*dt,g=Math.hypot(1,w),extra=Math.max(0,t-te);
  return {s:.95*tb+dt*(w+u0)/(g+g0)+.8*extra,tau:tb/g0+(Math.asinh(w)-rapid95)/ac+extra/g1,v:w/g};
 }
 const matchTime=atRestTime(inside)+accel.dt;
 const matchZ=body(matchTime).s-lapIndex*initial.lap-gap/g1;
 const near=[-.72,.32,matchZ-accel.dz];
 function cam(tau){
  if(tau<brakeEnd){
   const b=boostArc(tau,brakeEnd,rapid95,0);
   return {p:[initial.eye[0],initial.eye[1],initial.eye[2]+b.dz],w:[0,0,b.w],t:initial.t+b.dt,mode:'free'};
  }
  if(tau<=inside){
   let p=out;
   if(tau<outside)p=C.mix(travelStart,out,select(tau,brakeEnd,outside));
   else if(tau>leave){
    const phase=fraction(tau,leave,inside);
    p=C.mix(out,near,S(phase));
    // Bow behind the moving clock before closing the lateral distance.
    p[2]-=1.10*Math.sin(Math.PI*phase)**4;
   }
   return {p,w:[0,0,0],t:atRestTime(tau),mode:'static'};
  }
  const b=boostArc(tau-inside,matched-inside,0,rapid80),coast=Math.max(0,tau-matched);
  return {p:[near[0],near[1],near[2]+b.dz+u1*coast],w:[0,0,b.w],t:atRestTime(inside)+b.dt+g1*coast,mode:'free'};
 }
 const model={cam,body,tb,te};
 const def=getState();delete def.camera;
 Object.assign(def.settings,{fogDistance:0,transferEnabled:false,budget:512,rayMode:1,rayMix:1});
 const cube=def.objects.find(o=>o.id==='loopClock');const original=PortalGluing.normalize(def.mouths[2].gluing);
 if(original.handedness!=='preserve')throw Error('Unexpected starting parity');
 const flip=251,atSwitch=model.cam((flip+1)/60),anchorLap=Math.round(model.body(atSwitch.t).s/initial.lap);
 const post=model.body(model.te);let key='';
 function stage(k,t){
  const parity=k>=flip?'flip':'preserve';const tag=parity+' '+(t<model.tb?'start':t>=model.te?'end':k);
  if(key!==tag){
   const during=t>=model.tb&&t<model.te,at=during?t:model.te,b=during?model.body(at):post,v=t<model.tb?.95:during?b.v:.8;
   cube.velocity=[0,0,v];cube.name='循环时钟';cube.time=t<model.tb?0:at-(b.s-anchorLap*initial.lap)/v;
   cube.proper=t<model.tb?0:b.tau-(at-cube.time)*Math.sqrt((1-v)*(1+v));
   def.mouths[2].gluing=PortalGluing.normalize({handedness:parity});setScene(def);key=tag;
  }
  settings.rayMode=1;settings.rayMix=1;
 }
 
 function pose(k){
  const tau=(k+1)/60,{p,w,t,mode}=model.cam(tau),v=w.map(x=>x/gamma(w)),parkLook=C.unit(out.map(x=>-x));
  const a=select(tau,brakeEnd,outside),b=select(tau,leave,inside);
  const ahead=C.unit([.105,-.105,1]),base=C.unit(C.mix(C.mix(C.unit([1,-.145,0]),parkLook,a),ahead,b));
  const target=body(t),along=(target.s-lapIndex*initial.lap-p[2])/(gamma(w)*(1-v[2]*target.v));
  const towardCube=C.unit([-p[0],-p[1],along]);
  const weight=.69*select(tau,leave,inside-.4)*(1-select(tau,inside,matched));
  const look=C.unit(C.mix(base,towardCube,weight));
  camera.reset({chart:0,pair:0,q:p},look,[0,1,0]);const rec=C.snapshot(camera);
  rec.mode=mode;rec.U=PortalMotion.boost([1,0,0,0],v);rec.E=rec.E.map(e=>PortalMotion.boost(e,v));rec.coordinateTime=t;rec.properTime=initial.proper+tau;
  return {rec,fov:88+36*a-22*b-12*select(tau,inside,matched)};
 }
 const film=document.createElement('canvas'),matte=document.createElement('canvas');
 for(const c of [film,matte]){c.width=1920;c.height=1080;}
 const ctx=film.getContext('2d',{willReadFrequently:true}),mask=matte.getContext('2d',{willReadFrequently:true});
 function view(){draw({rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]},true);}
 function strength(k){const d=k-flip;if(d>=-18&&d<=-16)return .27;if(d>=-11&&d<=-8)return .60;
 if(d>=-4&&d<=3)return [.71,.86,1,1,1,.93,.87,.76][d+4];if(d>=6&&d<=9)return .59;if(d>=13&&d<=14)return .30;return 0;}
 function noise(x){x=Math.imul(x^123157,1597334677);return ((x^x>>>15)>>>0)/4294967296;}
 const palette=[[14,248,251],[248,33,147],[122,242,69],[255,186,38],[96,52,255]];
 function distort(k,power){
  settings.debug=61;view();mask.drawImage(canvas,0,0);settings.debug=0;
  const width=1920,height=1080,m=mask.getImageData(0,0,width,height).data,img=ctx.getImageData(0,0,width,height),dst=img.data,src=new Uint8ClampedArray(dst);
  let left=0,right=0,changed=0;
  for(let y=0;y<height;y++){const band=Math.floor(y/15),seed=band*823+Math.floor((k-flip+37)/2)*1897,r=noise(seed);
   const dx=Math.round((noise(seed+13)-.5)*138*power),split=Math.round((5+noise(seed+2)*25)*power);
   for(let x=0;x<width;x++){const i=4*(y*width+x);if(m[i]!==255||m[i+1]!==255||m[i+2]!==255)continue;
    if(x<width/2)left++;else right++;
    const cell=Math.floor(x/53),salt=seed+cell*157,lane=noise(salt+4),bold=lane>.66&&r<.74;
    const srcX=Math.min(width-1-split,Math.max(split,x+(r<.65?dx:0)));
    const a=bold?power*(.56+.30*noise(salt+77)):(y%15<2&&r<.82?power*.46:0);
    const ink=palette[Math.floor(noise(salt+3)*palette.length)];
    for(let c=0;c<3;c++){const j=4*(y*width+srcX+(1-c)*split)+c;dst[i+c]=src[j]*(1-a)+ink[c]*a;}
    if(Math.abs(dst[i]-src[i])+Math.abs(dst[i+1]-src[i+1])+Math.abs(dst[i+2]-src[i+2])>18)changed++;
   }}
  ctx.putImageData(img,0,0);window.fxInfo={k,left,right,changed};if(left<15000||right<15000||changed<5000)throw Error('Mask '+JSON.stringify(window.fxInfo));
 }
 window.chiralFrame=k=>{const tau=(k+1)/60,raw=model.cam(tau);stage(k,raw.t);const {rec,fov}=pose(k);C.install(camera,rec);settings.fov=fov;settings.debug=0;view();ctx.drawImage(canvas,0,0);
  window.lastHandoff={scene:{params:def.params,mouths:def.mouths,objects:def.objects,settings:def.settings},camera:rec,fov,lap:initial.lap,gap};const power=strength(k);if(power)distort(k,power);return film.toDataURL('image/jpeg',.965).split(',')[1];};
 function parity(k){const p=model.cam((k+1)/60);stage(k,p.t);const r=geometry.advance4({chart:0,pair:0,q:[0,0,0]},0,[Math.SQRT2,0,0,1],initial.lap,[[0,1,0,0],[0,0,1,0],[0,0,0,1]]);
 if(!r.ok||r.state.chart!==0)throw Error('seam audit');const f=r.vectors.map(v=>v.slice(1));return C.dot(f[0],[f[1][1]*f[2][2]-f[1][2]*f[2][1],f[1][2]*f[2][0]-f[1][0]*f[2][2],f[1][0]*f[2][1]-f[1][1]*f[2][0]]);}
 const signs=[parity(flip-1),parity(flip)];if(Math.abs(signs[0]-1)>1e-6||Math.abs(signs[1]+1)>1e-6)throw Error('parity '+signs);
 const samples=[];
 for(let k=-1;k<523;k++){
  const tau=(k+1)/FPS,{rec}=pose(k),p=cam(tau),b=body(p.t),v=p.w.map(x=>x/gamma(p.w));
  const separation=(b.s-lapIndex*initial.lap-p.p[2])*g1;
  if(tau>=brakeEnd&&tau<=inside){
   if(rec.mode!=='static'||rec.U[0]!==1||rec.U.slice(1).some(x=>x!==0)||rec.E.some(e=>e[0]!==0))throw Error('nonstatic move '+k);
   if(tau>brakeEnd&&Math.abs((p.t-cam(tau-1/FPS).t)*FPS-1)>1e-8)throw Error('static clock '+k);
  }
  if(tau>=matched&&(Math.abs(separation-gap)>1e-7||Math.abs(v[2]-.8)>1e-8))throw Error('comoving audit '+k);
  if(Math.abs(p.p[2])>3.299&&Math.hypot(p.p[0],p.p[1])<2.3)throw Error('camera reached throat '+k);
  if([-1,0,23,86,148,221,250,251,290,355,413,446,477,500,522].includes(k))
   samples.push({k,t:p.t,q:p.p,velocity:v,observer:rec.mode,properSeparation:separation,cubeSpeed:b.v});
 }
 return {signs,anchorLap,near,samples};
};
