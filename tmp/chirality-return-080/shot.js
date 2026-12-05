window.startChiral=function(initial){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
 const C=PortalStudioCore;
 
const S=s=>s*s*s*(10+s*(-15+6*s)), Sd=s=>30*s*s*(1-s)*(1-s), I=s=>s**4*(2.5-3*s+s*s);
const H=s=>s-6*s**3+8*s**4-3*s**5,Hd=s=>1-18*s*s+32*s**3-15*s**4;
function integ(f,lo,hi){let val=0;const n=Math.max(1,Math.ceil((hi-lo)*6)),st=(hi-lo)/n;
 for(let j=0;j<n;j++){const mid=lo+(j+.5)*st;for(const [x,w] of [[.1834346424956498,.362683783378362],[.525532409916329,.3137066458778873],[.7966664774136267,.2223810344533745],[.9602898564975363,.1012285362903763]])val+=st/2*w*(f(mid-x*st/2)+f(mid+x*st/2));}return val;}
const norm=a=>Math.hypot(...a),gamma=a=>Math.hypot(1,...a),diff=(a,b)=>a.map((x,i)=>x-b[i]);
function motion(initial,out,leave,dr,n,gap){
 const D=2.48,B=.285,w0=initial.U[3],q0=initial.eye,t0=initial.t,L=initial.lap,v=.8,g=5/3,u=4/3;
 const d=diff(out,q0);d[2]-=w0*B/2;
 function exit(q){const b=Math.min(1,q/B),s=q/D;
 const p=q0.map((v,i)=>v+d[i]*S(s)),w=d.map(x=>x*Sd(s)/D);
 p[2]+=w0*B*(b-I(b));w[2]+=w0*(1-S(b));return {p,w};}
 const ts=t0+integ(x=>gamma(exit(x).w),0,B)+integ(x=>gamma(exit(x).w),B,D);
 const tb=ts+.12,te=tb+1.03,ac=(u-w0)/(te-tb),g0=initial.U[0];
 function body(t){if(t<tb)return {s:.95*t,tau:t/g0,v:.95};
 const dt=Math.min(t,te)-tb,w=w0+ac*dt,gg=Math.hypot(1,w),extra=Math.max(0,t-te);
 return {s:.95*tb+dt*(w+w0)/(gg+g0)+v*extra,tau:tb/g0+(Math.asinh(w)-Math.asinh(w0))/ac+extra/g,v:w/gg};}
 const tl=ts+leave-D,local=body(tl).s-n*L;
 const z0=g*(out[2]-local),end=[-.72,.32,-gap],dl=[end[0]-out[0],end[1]-out[1],end[2]-z0];
 function prime(q){const s=q/dr,p=dl.map(x=>x*S(s)),w=dl.map(x=>x*Sd(s)/dr);
 p[2]-=u*dr*H(s);w[2]-=u*Hd(s);return {p,w};}
 function cam(tau){
 if(tau<=D){const {p,w}=exit(tau);return {p,w,t:t0+integ(x=>gamma(exit(x).w),0,Math.min(B,tau))+(tau>B?integ(x=>gamma(exit(x).w),B,tau):0)};}
 if(tau<=leave)return {p:out,w:[0,0,0],t:ts+tau-D};
 const q=Math.min(dr,tau-leave),coast=Math.max(0,tau-leave-dr),{p,w}=prime(q),dt=integ(x=>gamma(prime(x).w),0,q),gg=gamma(w);
 return {p:[out[0]+p[0],out[1]+p[1],out[2]+g*(p[2]+v*dt)+u*coast],w:[w[0],w[1],g*(w[2]+v*gg)],t:tl+g*(dt+v*p[2])+g*coast};}
 return {cam,body,tb,te,local,ts};}
 const leave=4.85,dr=3.20,gap=1.65,out=[-4,1.35,.3],model=motion(initial,out,leave,dr,6,gap);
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
 const clamp=s=>Math.max(0,Math.min(1,s)),ease=s=>S(clamp(s));
 function pose(k){
  const tau=(k+1)/60,{p,w,t}=model.cam(tau),v=w.map(x=>x/gamma(w)),parkLook=C.unit(out.map(x=>-x));
  const a=ease(tau/2.48),b=ease((tau-leave)/dr);
  const look=C.unit(C.mix(C.mix(C.unit([1,-.145,0]),parkLook,a),C.unit([.105,-.105,1]),b));
  camera.reset({chart:0,pair:0,q:p},look,[0,1,0]);const rec=C.snapshot(camera);
  rec.U=PortalMotion.boost([1,0,0,0],v);rec.E=rec.E.map(e=>PortalMotion.boost(e,v));rec.coordinateTime=t;rec.properTime=initial.proper+tau;
  return {rec,fov:88+36*a-25*b};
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
  const power=strength(k);if(power)distort(k,power);return film.toDataURL('image/jpeg',.965).split(',')[1];};
 function parity(k){const p=model.cam((k+1)/60);stage(k,p.t);const r=geometry.advance4({chart:0,pair:0,q:[0,0,0]},0,[Math.SQRT2,0,0,1],initial.lap,[[0,1,0,0],[0,0,1,0],[0,0,0,1]]);
 if(!r.ok||r.state.chart!==0)throw Error('seam audit');const f=r.vectors.map(v=>v.slice(1));return C.dot(f[0],[f[1][1]*f[2][2]-f[1][2]*f[2][1],f[1][2]*f[2][0]-f[1][0]*f[2][2],f[1][0]*f[2][1]-f[1][1]*f[2][0]]);}
 const signs=[parity(flip-1),parity(flip)];if(Math.abs(signs[0]-1)>1e-6||Math.abs(signs[1]+1)>1e-6)throw Error('parity '+signs);
 const samples=[-1,85,148,221,250,251,289,410,482,522].map(k=>{
  const p=model.cam((k+1)/60),b=model.body(p.t);return {k,t:p.t,q:p.p,velocity:p.w.map(x=>x/gamma(p.w)),cubeSpeed:b.v,properSeparation:(b.s-6*initial.lap-p.p[2])*5/3};});
 if(samples.slice(-2).some(x=>Math.abs(x.properSeparation-gap)>1e-7||Math.abs(x.velocity[2]-.8)>1e-8))throw Error('comoving audit');
 return {signs,anchorLap,samples};
};

