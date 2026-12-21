(function(root){'use strict';const P=root.ProperPortal,{add,sub,mul,dot,norm,md,sum,metric,setup}=P,G=root.PortalGeometry.prototype,old={};
for(const n of ['localEvent','worldEvent','localFour','worldFour','worldPoint','intersectMouth4','_enter4','_exit4','advance4'])old[n]=G[n];
const invFour=(F,k)=>[-md(F[0],k),...F.slice(1).map(e=>md(e,k))];
G.localEvent=function(i,time,p){const tr=setup(this).tracks[i];if(!tr.active)return old.localEvent.call(this,i,time,p);const e=tr.local([time,...p]);return {time:e.tau,q:e.y};};
G.worldEvent=function(i,time,p){const tr=setup(this).tracks[i];if(!tr.active)return old.worldEvent.call(this,i,time,p);const e=tr.event(time,p);return {time:e[0],q:e.slice(1)};};
G.localFour=function(i,k,time){const tr=setup(this).tracks[i];return tr.active?invFour(tr.at(time??this.mouths[i].clock??0).F,k):old.localFour.call(this,i,k);};
G.worldFour=function(i,k,time){const tr=setup(this).tracks[i];return tr.active?sum(tr.at(time??this.mouths[i].clock??0).F,k):old.worldFour.call(this,i,k);};
G.worldPoint=function(i,p,T=0){
 const tr=setup(this).tracks[i];if(!tr.active)return old.worldPoint.call(this,i,p,T);
 const center=tr.centerAt(T),tol=1e-12+8*Number.EPSILON*Math.abs(T);
 // At a fixed lab time a boosted spacelike label can have several events.
 // Start on the center slice; the editor needs one actual event on T.
 let t=center.tau;
 const width=tr.linearCenter?norm(p)*norm(center.F[0].slice(1))/center.F[0][0]:norm(p)*tr.bounds.maxGamma;
 for(let j=0;j<12;j++){
  const s=tr.at(t),X=add(s.z,sum(s.F.slice(1),p)),res=X[0]-T;
  if(Math.abs(res)<=tol)return X.slice(1);
  const dT=(1+dot(s.a,p))*s.F[0][0]+sum(s.F.slice(1),P.cross(s.w,p))[0];
  const next=t-res/dT;
  if(!Number.isFinite(next)||Math.abs(next-center.tau)>width+tol)break;
  t=next;
 }
 let span=width+tol,lo=center.tau-span,hi=center.tau+span;
 while(tr.event(lo,p)[0]>T||tr.event(hi,p)[0]<T){
  span*=2;lo=center.tau-span;hi=center.tau+span;
 }
 for(let j=0;j<64;j++){
  const mid=(lo+hi)/2,X=tr.event(mid,p);
  if(Math.abs(X[0]-T)<=tol||mid===lo||mid===hi)return X.slice(1);
  if(X[0]<T)lo=mid;else hi=mid;
 }
 return tr.event((lo+hi)/2,p).slice(1);
};
function bounds(tr,r){if(tr.box?.radius===r)return tr.box;const lo=Array(4).fill(Infinity),hi=Array(4).fill(-Infinity),v=tr.loop?[0,...tr.drift]:[0,0,0,0],accel=(tr.maxAccel??Math.max(...tr.keys.map(k=>norm(k.a)))),pads=v.map((vv,j)=>{const speed=Math.max(...tr.samples.map(s=>Math.abs(s.F[0][j]-vv*s.F[0][0]))),rate=accel*Math.sqrt(Math.abs(j===0?-1:1-vv*vv)+speed*speed)*Math.exp(accel*tr.dt);return tr.dt*(speed+rate*(r+tr.dt));});for(const s of tr.samples)for(let j=0;j<4;j++){const ext=r*Math.hypot(...s.F.slice(1).map(e=>e[j]-v[j]*e[0]))+pads[j],c=s.z[j]-v[j]*s.z[0];lo[j]=Math.min(lo[j],c-ext);hi[j]=Math.max(hi[j],c+ext);}if(tr.loop){lo[0]=-1e30;hi[0]=1e30;}return tr.box={lo,hi,radius:r,drift:v};}
function tubeRange(tr,X,K,r,max){const b=bounds(tr,r);return boxRange(sub(X,mul(b.drift,X[0])),sub(K,mul(b.drift,K[0])),b.lo,b.hi,max);}
function boxRange(X,K,lo,hi,max){let a=0,b=max;for(let j=0;j<4;j++){if(Math.abs(K[j])<1e-15){if(X[j]<lo[j]||X[j]>hi[j])return null;}else{let l=(lo[j]-X[j])/K[j],h=(hi[j]-X[j])/K[j];if(l>h)[l,h]=[h,l];a=Math.max(a,l);b=Math.min(b,h);}}return b>=a?[a,b]:null;}
function disk(y,R,a){return Math.hypot(Math.max(0,Math.hypot(y[0],y[1])-R),y[2])-a;}
function localTangent(e,K){const k=invFour(e.s.F,K),dt=k[0]/(1+dot(e.s.a,e.y)),v=sub(k.slice(1),mul(P.cross(e.s.w,e.y),dt));return [dt,...v];}
function planeStep(e,K,limit,a=0){if(Math.abs(e.y[2])<a)return 0;const rest=invFour(e.s.F,K),speed=norm(rest.slice(1)),w=norm(e.s.w),kt=Math.abs(rest[0]),M=2*w*speed*kt+w*w*(norm(e.y)+speed*limit)*kt*kt,d=Math.abs(e.y[2])-a,slope=Math.sign(e.y[2])*localTangent(e,K)[3];let safe;if(M===0)safe=slope<0?d/(-slope):d>0||slope>0?limit:0;else{const root=Math.sqrt(slope*slope+2*M*d);safe=slope>0?(root+slope)/M:root-slope>0?2*d/(root-slope):0;}return .8*Math.min(limit,safe);}
// Test the coefficients of z(l)=C(l)+A(l)cos(w k0 l)+B(l)sin(w k0 l).
// An identically coplanar ray has no normal crossing; only an inward rim hit
// remains. In particular a resting point on the spin axis must not stall.
function coplanar(e,K){const rest=invFour(e.s.F,K),p=e.y,v=rest.slice(1),w=norm(e.s.w),eps=64*Number.EPSILON*Math.max(1,norm(p),norm(rest));if(w*rest[0]===0)return Math.abs(p[2])+Math.abs(v[2])<=eps;
 const axis=mul(e.s.w,1/w),cp=axis[2]*dot(axis,p),cv=axis[2]*dot(axis,v);return Math.max(Math.abs(cp),Math.abs(cv),Math.abs(p[2]-cp),Math.abs(v[2]-cv),Math.abs(P.cross(axis,p)[2]),Math.abs(P.cross(axis,v)[2]))<=eps;}
function thinDiskHit(p,v,R,max){
 let h;
 if(v[3]!==0)h=-p[2]/v[3];
 else if(Math.abs(p[2])<=32*Number.EPSILON*Math.max(1,R)){
  const A=v[1]*v[1]+v[2]*v[2],B=p[0]*v[1]+p[1]*v[2],C=p[0]*p[0]+p[1]*p[1]-R*R,D=B*B-A*C;
  if(!(A>0&&B<0&&C>0&&D>=0))return null;h=C/(-B+Math.sqrt(D));
 }else return null;
 if(!(h>1e-8&&h<=max))return null;const q=add(p,mul(v.slice(1),h)),rho=Math.hypot(q[0],q[1]),rim=Math.abs(rho-R)<=64*Number.EPSILON*Math.max(1,R);
 if(rho>R&&!rim)return null;q[2]=0;return {t:h,p:q,face:-Math.sign(v[3]),rim};
}
function hitDynamic(g,i,X,K,max){const tr=g.proper.tracks[i],r=g.R+g.a,steady=tr.linearCenter&&tr.keys.every(k=>norm(sub(k.w,tr.keys[0].w))===0);let best=null;
 // In the inertial center frame an axial roll preserves the boundary.
 // Rotate the event into the actual frame only after the analytic hit.
 if(tr.axialRoll){
  const start=tr.local(X),rest=invFour(start.s.F,K);
  const hit=g.proper.thin?thinDiskHit(start.y,rest,g.R,max):root.PortalMotion.discHit(start.y,rest.slice(1),g.R,g.a,max);
  if(!hit)return null;
  const at=tr.local(add(X,mul(K,hit.t)));if(g.proper.thin)at.y[2]=0;
  return {...hit,p:at.y,i,localTime:at.tau,localK:invFour(at.s.F,K)};
 }
 if(g.proper.thin&&steady){const e=tr.local(X);if(coplanar(e,K)){const v=invFour(e.s.F,K).slice(1),A=dot(v,v),B=dot(e.y,v),C=dot(e.y,e.y)-g.R*g.R,D=B*B-A*C;if(!(A>0&&B<0&&C>0&&D>=0))return null;const t=C/(-B+Math.sqrt(D));if(!(t>1e-8&&t<=max))return null;const at=tr.local(add(X,mul(K,t)));at.y[2]=0;return {t,p:at.y,face:0,i,localTime:at.tau,localK:invFour(at.s.F,K),rim:true};}}
 const accept=(t,e,crossed=false)=>{if(t< -1e-12||t>max||(best&&t>=best.t))return;const rho=Math.hypot(e.y[0],e.y[1]),k=localTangent(e,K),dr=Math.max(0,rho-g.R),N=[e.y[0]*dr/Math.max(rho,1e-20),e.y[1]*dr/Math.max(rho,1e-20),e.y[2]];let rim=false;if(g.proper.thin){rim=Math.abs(rho-g.R)<=8e-9*g.R;if(t<1e-8||rho>g.R+8e-9*g.R||!rim&&!crossed&&(k[3]===0||e.y[2]*k[3]>0))return;e.y[2]=0;if(rim){e.y[0]*=g.R/rho;e.y[1]*=g.R/rho;}}else if(dot(N,k.slice(1))>=-1e-12*Math.max(norm(k.slice(1)),1e-30))return;best={t:Math.max(0,t),p:e.y,face:g.proper.thin?-Math.sign(k[3]):rho<=g.R?(e.y[2]>=0?1:-1):0,i,localTime:e.tau,localK:invFour(e.s.F,K),rim};};
 if(!tr.loop)for(const [s,sign] of [[tr.samples[0],-1],[tr.samples.at(-1),1]]){
  const p=invFour(s.F,sub(X,s.z)),k=invFour(s.F,K);
  const h=g.proper.thin?thinDiskHit(p.slice(1),k,g.R,max):root.PortalMotion.discHit(p.slice(1),k.slice(1),g.R,g.a,max);
  if(h){const t=s.t+p[0]+h.t*k[0];if(sign*(t-s.t)>=-1e-10)accept(h.t,{y:h.p,tau:t,s:tr.at(t)},g.proper.thin);}
 }
 const range=tubeRange(tr,X,K,r,Math.min(max,best?.t??Infinity));if(!range)return best;
 // A rotated disk can approach even where the instantaneous relative speed is zero.
 // The rounded mouth is its radius-R disk offset by a rotation-invariant ball.
 let sweepSpeed=0;
 if(tr.linearCenter){
  const rest=invFour(tr.samples[0].F,K);
  tr.maxTiltRate??=Math.max(...tr.keys.map(k=>Math.hypot(k.w[0],k.w[1])));
  sweepSpeed=norm(rest.slice(1))+Math.abs(rest[0])*g.R*tr.maxTiltRate;
 }
 let l=range[0],end=range[1],prev=null;const eps=2e-9*(g.proper.thin?g.R:Math.min(g.h,g.a,g.R)),minStep=1e-9/Math.max(norm(K),1);
 for(let j=0;j<4096&&l<=end;j++){const e=tr.local(add(X,mul(K,l))),f=disk(e.y,g.R,g.a);if(tr.loop||e.tau>=tr.start-1e-8&&e.tau<=tr.end+1e-8){if(g.proper.thin&&prev&&prev.z*e.y[2]<0){
   const root=prev.l+(l-prev.l)*prev.z/(prev.z-e.y[2]);
   accept(root,tr.local(add(X,mul(K,root))),true);if(best&&best.t<=l)return best;
  }
  if(f<eps&&(!prev||prev.f>=0)){let lo=prev?.l??l,hi=l;if(f<0&&prev)for(let b=0;b<25;b++){const mid=(lo+hi)/2,ee=tr.local(add(X,mul(K,mid)));if(disk(ee.y,g.R,g.a)>0)lo=mid;else hi=mid;}const at=tr.local(add(X,mul(K,hi)));accept(hi,at);if(best&&best.t<=l)return best;}}
  const lk=localTangent(e,K),speed=norm(lk.slice(1)),limit=.2/Math.max(norm(K.slice(1)),Math.abs(K[0])/tr.unitC,1e-20);let h=Math.max(minStep,Math.min(limit,Math.abs(f)/Math.max(sweepSpeed,2*speed,1e-8/tr.unitC)));if(steady)h=Math.max(h,planeStep(e,K,limit,g.a));prev={l,f,z:e.y[2]};l+=h;
 }
 if(l<=end)throw Error('运动门求交预算用尽，无法判定擦边接缝');return best;
}
G.intersectMouth4=function(i,pos,t,k,max=Infinity){const p=setup(this);if(p.thin&&!p.tracks[i].active){
 const e=this.localEvent(i,t,pos),v=this.localFour(i,k),hit=thinDiskHit(e.q,v,this.R,max);
 return hit&&{...hit,i,localTime:e.time+hit.t*v[0],localK:v};
 }return p.tracks[i].active?hitDynamic(this,i,[t,...pos],k,max):old.intersectMouth4.call(this,i,pos,t,k,max);};
G._enter4=function(hit,k,aux){const self=this,local=this.localFour;this.localFour=(i,w)=>local.call(self,i,w,hit.localTime);try{return old._enter4.call(this,hit,k,aux);}finally{this.localFour=local;}};
G._exit4=function(st,t,k,aux,side){const self=this,world=this.worldFour;this.worldFour=(i,w)=>world.call(self,i,w,t);try{return old._exit4.call(this,st,t,k,aux,side);}finally{this.worldFour=world;}};
function bil(M,a,b){return mul(sub(sub(M.gamma(add(a,b)),M.gamma(a)),M.gamma(b)),.5);}
function rk(g,st,z,k,vs,h){const rhs=(z,k,vs)=>{const M=metric(g,{...st,q:z.slice(1)},z[0]);return {z:k,k:mul(M.gamma(k),-1),vs:vs.map(v=>mul(bil(M,k,v),-1))};},shift=(r,s)=>[add(z,mul(r.z,s)),add(k,mul(r.k,s)),vs.map((v,i)=>add(v,mul(r.vs[i],s)))],a=rhs(z,k,vs),b=rhs(...shift(a,h/2)),c=rhs(...shift(b,h/2)),d=rhs(...shift(c,h)),combine=(v,A,B,C,D)=>add(v,mul(add(add(A,mul(B,2)),add(mul(C,2),D)),h/6));return {z:combine(z,a.z,b.z,c.z,d.z),k:combine(k,a.k,b.k,c.k,d.k),vs:vs.map((v,i)=>combine(v,a.vs[i],b.vs[i],c.vs[i],d.vs[i]))};}
function inside(g,st,q){if(st.chart===3)return Math.abs(q[0])<=g.L&&Math.abs(q[1])<=Math.PI/2;return Math.abs(q[2])<=g.L&&Math.hypot(q[0],q[1])<=g.R;}
// In a stationary throat eliminate the normal momentum using its two exact
// first integrals (Killing energy and causal norm). Expand the discriminant
// before evaluation: for swept rest, E^2+kappa L^2 is exactly zero and the
// physically decisive O(h^2) terms are not subtracted from numbers near one.
function stationaryConstraint(g,st,r,I){const M=metric(g,{...st,q:r.z.slice(1)},r.z[0]),si=M.b.si,p=M.b.sc.map((s,j)=>s*s*(r.k[j+1]+M.beta[j]*r.k[0]));let b=0,p2=0;for(let j=0;j<3;j++)if(j!==si){b+=M.beta[j]*p[j];p2+=p[j]*p[j]/(M.b.sc[j]*M.b.sc[j]);}
 const C=(M.L-M.normalW)*(M.L+M.normalW),base=I.kappa<0?(Math.abs(I.E)-Math.sqrt(-I.kappa)*M.L)*(Math.abs(I.E)+Math.sqrt(-I.kappa)*M.L):I.E*I.E+I.kappa*M.L*M.L;
 const terms=[base,-I.kappa*M.normalW*M.normalW,-2*I.E*b,b*b,-C*p2],D=terms.reduce((a,b)=>a+b,0),tol=32*Number.EPSILON*terms.reduce((s,v)=>s+Math.abs(v),0);
 if(D< -tol)return null;
 const energy=b-I.E;
 const normal=C===0 ? -energy/M.beta[si] : Math.sign(r.k[si+1]||I.direction)*Math.sqrt(Math.max(0,D))/M.N;
 const drag=M.beta[si]*normal;
 // (energy+drag)(energy-drag) = C*(normal²+p_tangent²-kappa).
 // At a null generator both invariants leave the affine scale free.
 const t=energy*drag<0 ? (normal*normal+p2-I.kappa)/(energy-drag)
   : C!==0 ? (energy+drag)/C : r.k[0];
 r.k=[t,...p.map((v,j)=>j===si?normal:v/(M.b.sc[j]*M.b.sc[j])-M.beta[j]*t)];return r;
}
function temporalStep(p,pair,t,kt){if(Math.abs(kt)<1e-15)return Infinity;let h=Infinity;for(const tr of p.tracks.slice(2*pair,2*pair+2)){if(!tr.active)continue;let d=0;if(!tr.loop){if(t<tr.start){if(kt<0)continue;d=tr.start-t;}else if(t>tr.end){if(kt>0)continue;d=t-tr.end;}}h=Math.min(h,Math.max(d,4*tr.dt)/Math.abs(kt));}return h;}
// V=dx/dT stays finite near a stationary null generator. The geodesic equation
// gives d log(dT/dτ)/dT = -Γ⁰(V,V). A positive limiting rate makes the
// remaining proper time asymptotic to 1/(rate*dT/dτ).
function futureEndSample(M,kc,time,chart){
 const kt=kc[0],V=kc.map(v=>v/kt);
 const spatialSize=v=>Math.hypot(...M.b.sc.map((s,j)=>s*v[j+1]))/M.N;
 const drift=spatialSize(V),nullResidual=Math.abs(M.g[0][0])/(M.N*M.N);
 if(!(drift<.01&&nullResidual<1e-4))return null;
 const generator=M.gamma([1,0,0,0]),rate=-M.gamma(V)[0];
 const force=spatialSize(generator)/(-generator[0]);
 if(!(generator[0]<0&&force<.01&&rate>0&&Number.isFinite(rate)))return null;
 return {time,chart,drift,nullResidual,force,rate,logKt:Math.log(kt)};
}
G.advance4=function(input,time,tangent,delta,aux=[],freeObserver=false){const p=setup(this);if(!p.active)return old.advance4.call(this,input,time,tangent,delta,aux);let st={...input,q:input.q.slice()},k=tangent.slice(),vs=aux.map(v=>v.slice()),left=delta,travelled=0,transitions=0,iterations=0,maxEnergyError=0,invariants=null,endStart=null;const out=(ok,reason='')=>({state:st,time,k,vectors:vs,travelled,remaining:left,transitions,iterations,maxEnergyError,ok,reason});const install=r=>{st=r.state;time=r.time;k=r.k;vs=r.vectors;invariants=null;endStart=null;};
 try{for(let cycle=0;cycle<16000&&left>Math.max(1e-13,delta*1e-12);cycle++){iterations++;
  if(st.chart===0){const hit=this.mouths.map((_,i)=>{if(p.thin&&st.thinContact===i){const tr=p.tracks[i],planar=!tr.active||tr.keys.every(c=>c.a[2]===0&&c.w[0]===0&&c.w[1]===0);if(planar){const N=tr.active?tr.samples[0].F[3]:this.worldFour(i,[0,0,0,1]);if(Math.abs(md(N,k))<1e-12*Math.max(1,norm(k)))return null;}delete st.thinContact;}return this.intersectMouth4(i,st.q,time,k,left);}).filter(Boolean).sort((a,b)=>a.t-b.t)[0],h=hit?Math.min(left,hit.t):left;st.q=add(st.q,mul(k.slice(1),h));time+=k[0]*h;left-=h;travelled+=h;if(!hit)break;if(p.thin){const r=P.crossThin(this,hit,k,vs);install(r);transitions+=r.reflected?1:2;}else{install(this._enter4(hit,k,vs));transitions++;}continue;}
  if(!p.pairs[st.pair||0]){const speed=norm(k.slice(1));if(speed<1e-15){time+=k[0]*left;travelled+=left;left=0;break;}const r=this.advance(st,mul(k.slice(1),1/speed),speed*left,vs.map(v=>v.slice(1)),{stopAtExit:true}),h=r.ok&&!r.exitSide?left:Math.min(left,r.travelled/speed);r.state.pair=st.pair||0;st=r.state;time+=k[0]*h;left-=h;travelled+=h;k=[k[0],...mul(r.dir,speed)];vs=vs.map((v,i)=>[v[0],...r.vectors[i]]);if(!r.ok)return out(false,r.reason);if(r.exitSide){install(this._exit4(st,time,k,vs,r.exitSide));transitions++;}continue;}
  const M=metric(this,st,time),kc=M.toCoord(k),vc=vs.map(v=>M.toCoord(v)),z=[time,...st.q],si=st.chart===3?0:2,s=st.q[si],ds=kc[si+1];
  const stationary=p.stationary[st.pair||0];
  if(!invariants&&stationary&&(!(this.mouths[0].unitC>100)||md(k,k)>=0))invariants={E:-M.N*k[0]+M.beta.reduce((sum,v,j)=>sum+v*M.b.sc[j]*k[j+1],0),kappa:md(k,k),direction:Math.sign(ds)||1};
  if(Math.abs(s)>=this.L-1e-10*this.h&&s*ds>0){st.q[si]=Math.sign(s)*this.L;install(this._exit4(st,time,k,vs,Math.sign(s)));transitions++;continue;}
  if(st.chart===3&&Math.abs(st.q[1])>=Math.PI/2-1e-10&&st.q[1]*kc[2]>0){const r=this.rimToFace(st,k.slice(1),vs.map(v=>v.slice(1)),Math.sign(st.q[1]));st=r.state;k=[k[0],...r.dir];vs=vs.map((v,i)=>[v[0],...r.vectors[i]]);transitions++;continue;}
  if(st.chart!==3&&Math.hypot(st.q[0],st.q[1])>=this.R-1e-10&&dot(st.q.slice(0,2),kc.slice(1,3))>0){const r=this.faceToRim(st,k.slice(1),vs.map(v=>v.slice(1)));st=r.state;k=[k[0],...r.dir];vs=vs.map((v,i)=>[v[0],...r.vectors[i]]);transitions++;continue;}
  if(freeObserver&&stationary&&k[0]>1/Math.sqrt(Number.EPSILON)&&Number.isFinite(kc[0])){
   const sample=futureEndSample(M,kc,time,st.chart);
   if(!sample||!endStart||endStart.chart!==st.chart||sample.logKt<=endStart.logKt||Math.abs(sample.rate/endStart.rate-1)>.02)endStart=sample;
   else{
    const gain=sample.logKt-endStart.logKt,elapsed=time-endStart.time;
    const tail=(1/kc[0])/sample.rate,roundoff=64*Number.EPSILON;
    if(gain>=24&&Math.abs(gain/(elapsed*endStart.rate)-1)<.02&&
       sample.drift<=endStart.drift+roundoff&&sample.nullResidual<=endStart.nullResidual+roundoff&&sample.force<=endStart.force+roundoff&&
       tail<Math.min(left,Number.EPSILON*travelled))
     return {...out(false,'轨迹疑似未来不完备，已终止'),termination:'future-incomplete'};
   }
  }else endStart=null;
  let h=Math.min(left,.035/Math.max(norm(k.slice(1)),Math.abs(k[0])/(this.mouths[0].unitC||1),1e-20),.045*this.h/Math.max(Math.abs(ds),1e-12),temporalStep(p,st.pair||0,time,kc[0]));if(st.chart===3)h=Math.min(h,.045/Math.max(Math.abs(kc[2]),Math.abs(kc[3]),1e-12));if(this.h<.01*this.R)h=Math.min(h,.15*Math.sqrt(this.h/Math.max(Math.abs(M.gamma(kc)[si+1]),1e-30)));let r=rk(this,st,z,kc,vc,h);
  // The old |ds| bound becomes ineffective at a turning point. Resolve thin
  // layers with step doubling, including auxiliary frame transport, rather
  // than projecting a drifted tangent back onto its original norm.
  if(this.h<.01*this.R){for(let retry=0;retry<18;retry++){
   const half=rk(this,st,z,kc,vc,h/2),two=rk(this,st,half.z,half.k,half.vs,h/2),scale=M.b.sc;
   const error=Math.max(Math.abs(two.z[si+1]-r.z[si+1])/this.h,...two.k.map((v,j)=>Math.abs(v-r.k[j])*(j?scale[j-1]:1)/Math.max(1,norm(k))),...two.vs.flatMap((v,j)=>v.map((x,l)=>Math.abs(x-r.vs[j][l])*(l?scale[l-1]:1)/Math.max(1,norm(vs[j])))));
   const constrained=invariants?stationaryConstraint(this,st,two,invariants):two;
   if(error<2e-8&&constrained){r=constrained;break;}if(retry===17)throw Error('薄层积分未达到局部误差要求');h*=constrained?Math.max(.15,.8*Math.pow(2e-8/error,.2)):.5;r=rk(this,st,z,kc,vc,h);
  }}
  if(!inside(this,st,r.z.slice(1))){let lo=0,hi=h;for(let n=0;n<22;n++){const mid=(lo+hi)/2,trial=rk(this,st,z,kc,vc,mid);if(inside(this,st,trial.z.slice(1)))lo=mid;else hi=mid;}h=hi;r=rk(this,st,z,kc,vc,h);}
  if(invariants&&this.h<.01*this.R){r=stationaryConstraint(this,st,r,invariants);if(!r)throw Error('薄层出口超出能量允许区域');}
  time=r.z[0];st.q=r.z.slice(1);const end=metric(this,st,time);const oldNorm=md(k,k);k=end.toFrame(r.k);vs=r.vs.map(v=>end.toFrame(v));maxEnergyError=Math.max(maxEnergyError,Math.abs(md(k,k)-oldNorm));left-=h;travelled+=h;
 }
 return out(left<=Math.max(1e-11,delta*1e-10),left>1e-10?'动态四维测地线预算用尽':'');}catch(e){return out(false,e.message);}
};
P.bounds=bounds;P.invFour=invFour;P.localTangent=localTangent;P.rk=rk;P.original=old;
P.install=g=>{for(const n of Object.keys(old))g[n]=g.proper.active?G[n]:old[n];};
})(globalThis);
