// In a flat face the two developments are related by ONE constant similarity.
// Keep the rounded outer half torus. Expose its inner cylinder in the opposite
// face and move the branch cut to the other side, preserving both banks.
const PortalPassage=(()=>{
 const P=ProperPortal,{add,sub,mul,dot,norm,md}=P,PI=Math.PI;
 const close=(x,y)=>Math.abs(x-y)<=3e-10*Math.max(1,Math.abs(x),Math.abs(y));
 const frame=(g,i)=>P.inertial(g.mouths[i],0);
 function match(g,i){
  const j=i^1,a=g.scales[i],b=g.scales[j],A=g.proper.tracks[i],B=g.proper.tracks[j];
  if(a.e!==b.e||a.e&&(!close(a.om*a.b,b.om*b.b)||!close(Math.cos(a.phase),Math.cos(b.phase))||!close(Math.sin(a.phase),Math.sin(b.phase))))return false;
  if(!A.active&&!B.active)return true;
  if(!A.active||!B.active||!!A.loop!==!!B.loop||!!A.harmonic!==!!B.harmonic)return false;
  const T=(i,k)=>PortalScale.local(g.scales[i],k.tau).t;
  if(A.loop&&(!close(T(i,A.keys[0]),T(j,B.keys[0]))||!close(T(i,A.keys.at(-1)),T(j,B.keys.at(-1)))))return false;
  // The union of knots partitions both controls into polynomials of degree
  // at most five (cubic for the tabulated harmonic). Equal nodal values
  // determine the whole polynomial. Compare polar and axial vectors AFTER J.
  const times=Array.from(new Set([...A.keys.map(k=>T(i,k)),...B.keys.map(k=>T(j,k))])).sort((x,y)=>x-y);
  for(let k=1;k<times.length;k++)for(let s=0;s<6;s++){
   const t=times[k-1]+(times[k]-times[k-1])*(s+.5)/6;
   const [x,y]=P.data(g,i>>1,t).map(P.unfold);
   if(!x.a.every((v,n)=>close(v,y.a[n]))||!x.w.every((v,n)=>close(v,y.w[n])))return false;
  }
  return true;
 }
 // Enclose axial motion in its initial inertial development. Enclose the
 // entire cubic Hermite arc by its Bezier control polygon, including tails.
 function axial(g,i){
  g=PortalScale.chart(g,i>>1);
  const tr=g.proper.tracks[i],b=g.scales[i].b,a=g.a*b;
  if(!tr.active||tr.axialRoll)return [-a,a];
  if(!tr.keys.every(k=>!k.a[0]&&!k.a[1]&&!k.w[0]&&!k.w[1]))return null;
  const F=frame(g,i),n=F.F[3],v=q=>md(q,n),first=tr.samples[0],last=tr.samples.at(-1);
  if(tr.loop?Math.abs(v(tr.cycleDelta))>2e-9*tr.period:Math.max(Math.abs(v(first.F[0])),Math.abs(v(last.F[0])))>2e-9)return null;
  let lo=Infinity,hi=-Infinity;
  for(const p of tr.samples){
   const z=v(sub(p.z,F.z)),d=Math.abs(v(p.F[0]))*tr.dt/3;
   // On a simultaneous inertial slice a fixed proper normal length contracts.
   lo=Math.min(lo,z-d-a);hi=Math.max(hi,z+d+a);
  }
  return [lo,hi];
 }
 // For a moving or pulsating aperture keep the outer annulus in the
 // original chart. Certify a stationary coaxial subdisk which stays clear
 // of the rim throughout the track. In the inertial reference, |M v| >=
 // |v| for a boosted spatial vector. Subtract its bounded normal projection.
 function windowBounds(g,i){
  g=PortalScale.chart(g,i>>1);
  const a=axial(g,i),tr=g.proper.tracks[i],s=g.scales[i];
  if(a&&!s.e)return {ax:a,r:g.R*s.b,outer:(g.R+g.a)*s.b};
  const r0=g.R*s.b*(1-s.e),r1=g.R*s.top,b=g.a*s.top;
  if(!tr.active||tr.axialRoll)return {ax:[-b,b],r:r0*(1-1e-5),outer:r1+b};
  const f=frame(g,i),inv=v=>P.invFour(f.F,v),S=tr.samples;
  if(tr.loop?norm(inv(tr.cycleDelta).slice(1))>1e-9*tr.period:
    [S[0],S.at(-1)].some(p=>norm(inv(p.F[0]).slice(1))>1e-9))return null;
  let lo=Infinity,hi=-Infinity,r=r0,outer=0;
  const dt=tr.dt,k=Math.max(...tr.keys.map(k=>norm(k.a)+norm(k.w)));
  const rot=Math.expm1(2*k*dt);
  if(tr.spinAxis&&tr.loop&&!tr.axialRoll&&Math.abs(Math.sin(tr.spinTotal/2))>1e-9)return null;
  for(const p of S){
   const z=inv(sub(p.z,f.z)),[u,x,y,w]=p.F.map(inv);
   const pad=(u[0]+norm(u.slice(1)))*rot;
   const drift=dt*(norm(u.slice(1))+pad),slope=Math.hypot(x[3],y[3])+pad;
   if(w[3]<=pad||slope>=1)return null;
   const offset=Math.hypot(z[1],z[2])+drift+(Math.hypot(w[1],w[2])+pad)*b;
   r=Math.min(r,Math.sqrt((1-slope)*(1+slope))*r0-offset);
   outer=Math.max(outer,offset+(u[0]+pad)*(r1+b));
   const hz=drift+(r1+b)*slope+(Math.abs(w[3])+pad)*b;
   lo=Math.min(lo,z[3]-hz);hi=Math.max(hi,z[3]+hz);
  }
  return r>0?{ax:[lo,hi],r:r*(1-1e-5),outer}:null;
 }
 const circles=new Map();
 function circle(n){
  if(!circles.has(n))circles.set(n,Array.from({length:n},(_,i)=>[Math.cos(2*PI*i/n),Math.sin(2*PI*i/n)]));
  return circles.get(n);
 }
 // Convex space-time feasibility, one time at scene compilation. The guest
 // variables are (t,z,x,y). Eliminate unbounded t,z, then clip a circumscribed
 // disk in x,y. No time samples, no finite horizon on a boost or a null cap.
 function possible(rows,polygon){
  for(let j=0;j<2;j++){
   const plus=[],minus=[],next=[];
   for(const p of rows){
    if(Math.abs(p[j])<1e-13)next.push(p);
    else (p[j]>0?plus:minus).push(p);
   }
   for(const p of plus)for(const q of minus){
    const a=p[j],b=-q[j],d=1/Math.max(a,b);
    next.push(p.map((x,k)=>(b*x+a*q[k])*d));
   }
   rows=next;
  }
  for(const f of rows){
   const [,,a,b,c]=f,Q=[];let X=polygon.at(-1),l=a*X[0]+b*X[1]+c;
   for(const Y of polygon){
    const r=a*Y[0]+b*Y[1]+c;
    if((l>=0)!==(r>=0)){const t=l/(l-r);Q.push([X[0]+t*(Y[0]-X[0]),X[1]+t*(Y[1]-X[1])]);}
    if(r>=0)Q.push(Y);l=r;X=Y;
   }
   if(!Q.length)return false;
   polygon=Q;
  }
  return true;
 }
 const offset=(row,c)=>[...row.slice(0,4),row[4]+c];
 const lt=(s,m)=>offset(mul(s,-1),m);
 function tube(g,j,cut,N){
  g=PortalScale.chart(g,j>>1);
  const B=frame(g,j),s=g.scales[j],r=cut?.outer??(g.R+g.a)*s.top,ax=cut?.ax??axial(g,j),tr=g.proper.tracks[j];
  const rad=r/Math.cos(PI/N),disk=circle(N).map(p=>mul(p,rad));
  if(!ax&&!tr.linearCenter){
   return P.envelopes(tr,r).map(e=>{
    const [x,y,z]=e.extent||[e.r,e.r,e.r];
    return {O:[0,...e.p],U:[1,...e.v],W:[0,0,0,1],X:[0,1,0,0],Y:[0,0,1,0],polygon:[[x,y],[-x,y],[-x,-y],[x,-y]],
     constraints:[[0,1,0,0,z],[0,-1,0,0,z],...(isFinite(e.lo)?[[1,0,0,0,-e.lo]]:[]),...(isFinite(e.hi)?[[-1,0,0,0,e.hi]]:[])]};
   });
  }
  const sign=cut?.sign||1,bounds=cut?cut.ax:ax&&!s.e?ax:tr.active&&!tr.axialRoll?[-r,r]:[-g.a*s.top,g.a*s.top];
  const lo=Math.min(...bounds.map(x=>sign*x)),hi=cut?cut.h:Math.max(...bounds.map(x=>sign*x));
  const common={O:B.z,U:B.F[0],W:mul(B.F[3],sign),X:B.F[1],Y:B.F[2],polygon:disk};
  const base=cut?.skew?cut.start:hi;
  const out=[{...common,constraints:[[0,1,0,0,-lo],[0,-1,0,0,base]]}];
  if(cut?.skew){
   const v=add(mul(common.X,cut.skew[0]),mul(common.Y,cut.skew[1]));
   common.W=add(common.W,v);common.O=sub(common.O,mul(v,base));
   if(hi>base)out.push({...common,constraints:[[0,1,0,0,-base],[0,-1,0,0,hi]]});
  }
  if(cut?.grow)out.push({...common,constraints:[[0,1,0,0,-hi],[1,-1,0,0,cut.b]]});
  return out;
 }
 function clear(g,i,cut,j,other,N=24){
  const F=frame(g,i),r=cut.r,R=cut.outer,eps=2e-6*R;
  const dirs=circle(N),inside=r*Math.cos(PI/N)-eps;
  for(const G of tube(g,j,other,N))for(const shear of (cut.skew?[false,true]:[false])){
   const [T,x,y,Z]=F.F.map((e,k)=>[G.U,G.W,G.X,G.Y,sub(G.O,F.z)].map(v=>md(e,v)*(k===0?-1:k===3?cut.sign:1)));
   const start=[...G.constraints,offset(Z,-cut.low+eps)];
   const X=shear?sub(x,mul(offset(Z,-cut.start),cut.skew[0])):x;
   const Y=shear?sub(y,mul(offset(Z,-cut.start),cut.skew[1])):y;
   if(cut.skew)start.push(shear?offset(Z,-cut.start+eps):lt(Z,cut.start+eps));
   if(!possible(start,G.polygon))continue;
   const along=([x,y])=>add(mul(X,x),mul(Y,y));
   // Each direction certifies a separating plane outside the entire tube.
   const center=[X[4],Y[4]],axis=[X[0],Y[0]],normal=[-axis[1],axis[0]];
   let far=false;
   for(const d of [center,normal,mul(normal,-1),...circle(8)]){
    const n=norm(d);if(n>1e-12&&!possible([...start,lt(along(mul(d,1/n)),R+eps)],G.polygon)){far=true;break;}
   }
   if(far)continue;
   const slope=offset(T,cut.b);
   const cap=[...start,offset(Z,-cut.h+eps),...(cut.grow?[offset(sub(Z,slope),eps)]:[])];
   const box=circle(8).map(d=>lt(along(d),R+eps));
   if(possible(cap,G.polygon)&&possible([...cap,...box],G.polygon))return false;
   for(const end of [lt(Z,cut.h+eps),...(cut.grow?[offset(sub(slope,Z),eps)]:[])]){
    const slab=[...start,end];
    if(!possible(slab,G.polygon))continue;
    for(const d of dirs){
     const wall=offset(along(d),-inside);
     if(possible([...slab,wall],G.polygon)&&possible([...slab,wall,...box],G.polygon))return false;
    }
   }
  }
  return true;
 }
 function find(g,i,j,cuts){
  g=PortalScale.chart(g,i>>1);
  const k=i^1,si=g.scales[i],sk=g.scales[k],A=windowBounds(g,i),B=windowBounds(g,k);
  if(!close(g.L,g.a))return {nonflat:true,error:'背景门面需要 h = 2a/π'};
  if(!match(g,i))return {nonflat:true,error:'两端的尺度比或展开后的加速度、角速度不匹配，门面不是平直背景'};
  if(!A||!B)return {error:'无法在完整运动历史中证明存在持续避开曲率门框的平直窗口'};
  const ref=m=>g.mouths[m].motion?.reference??g.mouths[m].clock??0;
  if(g.proper.tracks[i].active&&!close(ref(i)/si.b,ref(k)/sk.b))return {error:'两端运动的参考事件未对齐，不能使用同一惯性展开'};
  const F=frame(g,i),G=frame(g,j),D=P.invFour(F.F,sub(G.z,F.z)),U=P.invFour(F.F,G.F[0]);
  const beta=U[3]/U[0],moving=Math.abs(beta)>1e-12;
  const sign=moving?Math.sign(beta):D[3]>0?-1:1;
  const T=moving?D[0]-D[3]/beta:0;
  const R=g.R,a=g.a,ids=g.mouths.map((m,n)=>n).filter(n=>n!==i&&n!==k);
  const test=(C,E,N)=>{
   if(!clear(g,i,C,k,E,N)&&!clear(g,k,E,i,C,N))return false;
   for(const n of ids)if(!clear(g,i,C,n,cuts[n],N)||!clear(g,k,E,n,cuts[n],N))return false;
   return true;
  };
  for(const N of [24,96])for(const s of (moving?[sign]:[sign,-sign])){
   const radius=Math.min(A.r/si.b,B.r/sk.b);
   const raw=(sign,bounds,b)=>({...bounds,sign,r:radius*b,inset:radius<g.R*(1-1e-8),
    low:Math.min(...bounds.ax.map(x=>x*sign)),base:Math.max(...bounds.ax.map(x=>x*sign))/b});
   const c=raw(s,A,si.b),e=raw(-s,B,sk.b),height=Math.max(c.base,e.base,a);
   const heights=[height];
   if(!moving&&!g.proper.tracks[j].active){
    // Tangency of the far side of the visitor to the cap gives the first
    // possible depth. A deeper cut would unnecessarily broaden its mate.
    const z=G.F.slice(1).map(v=>md(v,F.F[3])),u=g.scales[j].top;
    const guest=g.shapes[j>>1];
    const reach=(s*D[3]+u*((guest.R+guest.a)*Math.hypot(z[0],z[1])/Math.cos(PI/N)+guest.a*Math.abs(z[2])))/si.b;
    if(reach>=height)heights.push(reach+R*1e-5);
   }
   for(const x of (moving?[.1,.5,1,2,4]:[.04,.08,.12,.16,.2,.26,.32,.4,.5,.65,.8,1,1.4,2,3,4]))heights.push(height+R*x);
   for(const H of heights){
    const make=(base,b)=>({...base,h:H*b,start:height*b,grow:moving,b:moving?b*(H-Math.min(T,0)/si.b):0});
    const C=make(c,si.b),E=make(e,sk.b);
    if(moving&&Math.hypot(U[1],U[2])>1e-12){
     C.skew=[U[1]/Math.abs(U[3]),U[2]/Math.abs(U[3])];
     E.skew=g.gluingVector(k,g.gluingVector(i,[...C.skew,0],true)).slice(0,2);
    }
    if(test(C,E,N))return {i,j,C,E};
   }
  }
  return {error:'无法分离门框世界管与配对切面。请检查整个运动过程中的门框间隙、入射方向和时钟'};
 }
 function prepare(g,original){
  const p=P.setup(g);
  if(p.separation)return p.separation;
  try{return p.separation=original(g);}catch(err){
   if(p.thin||g.hasSingular)throw err;
   const conflicts=[];
   for(let i=0;i<g.mouths.length;i++)for(let j=i+1;j<g.mouths.length;j++){
    try{P.validatePair(g,p,i,j);}catch(e){
     if(!p.tracks[i].active&&!p.tracks[j].active&&!e.collision)throw e;
     conflicts.push([i,j]);
    }
   }
   if(!conflicts.length)throw err;
   const cuts=Array(g.mouths.length).fill(null),groups=[],id=i=>(1+(i>>1))+(i%2?'B':'A');
   for(const [a,b] of conflicts){
    if(cuts[a]||cuts[b])continue;
    const errors=[];
    for(const i of [a,b].sort((i,j)=>g.scales[j].b-g.scales[i].b)){
     const j=i===a?b:a,plan=find(g,i,j,cuts);
     if(plan.error){errors.push(id(i)+' 作背景时，'+plan.error);if((i^1)===j&&plan.nonflat)break;continue;}
     cuts[i]=plan.C;cuts[i^1]=plan.E;groups.push({host:i,guest:j});break;
    }
    if(!cuts[a]&&!cuts[b])throw Error(errors.join('。'));
   }
   p.cuts=cuts;p.active=true;P.install(g);
   p.passage={...groups[0],groups,conflicts,method:'flat-face-recut',allTimes:true};
   return p.separation={ok:true,...p.passage};
  }
 }
 function removed(g,i,x,t,p){
  g=PortalScale.chart(g,i>>1);
  const c=g.proper?.cuts?.[i];
  if(c){
   const q=P.original.localEvent.call(g,i,t,x).q;
   if(Math.hypot(q[0],q[1])<c.r)return false;
  }
  return Math.hypot(Math.max(0,Math.hypot(p[0],p[1])-g.R),p[2])<g.a-g.eps;
 }
 return {prepare,match,removed};
})();
globalThis.PortalPassage=PortalPassage;
