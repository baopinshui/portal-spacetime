/* Proper-clock portal: numerical Lorentz-frame worldlines and intrinsic metric.
 * c=1. Public vectors use time first. Motion keys prescribe body-frame proper
 * acceleration and angular velocity, never a coordinate displacement field.
 * No motion: the original exact inertial implementation remains in charge. */
(function(root){'use strict';
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),md=(a,b)=>dot(a,b)-2*a[0]*b[0];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],zero=()=>[0,0,0],mix=(a,b,t)=>add(mul(a,1-t),mul(b,t));
const smooth=x=>x*x*x*(10+x*(-15+6*x)),smoothD=x=>30*x*x*(1-x)*(1-x);
const sum=(columns,v)=>columns.reduce((s,c,i)=>add(s,mul(c,v[i])),columns[0].map(()=>0));
function orth(F){const U=mul(F[0],1/Math.sqrt(-md(F[0],F[0]))),out=[U];for(let i=1;i<4;i++){let v=add(F[i],mul(U,md(F[i],U)));for(let j=1;j<i;j++)v=sub(v,mul(out[j],md(v,out[j])));out.push(mul(v,1/Math.sqrt(md(v,v))));}return out;}
function derivative(F,a,w){return [sum(F.slice(1),a),...F.slice(1).map((e,i)=>add(mul(F[0],a[i]),sum(F.slice(1),cross(w,[+(i===0),+(i===1),+(i===2)]))))];}
function herm(a,b,da,db,h,x){const x2=x*x,x3=x2*x;return a.map((v,i)=>(2*x3-3*x2+1)*v+(x3-2*x2+x)*h*da[i]+(-2*x3+3*x2)*b[i]+(x3-x2)*h*db[i]);}
function hermD(a,b,da,db,h,x){return a.map((v,i)=>(6*x*x-6*x)*(v-b[i])/h+(3*x*x-4*x+1)*da[i]+(3*x*x-2*x)*db[i]);}
function keysOf(m){if(!m.motion)return null;const ks=m.motion.keys;if(!Array.isArray(ks)||ks.length<2)throw Error('门运动 keys 至少需要两个关键点');const out=ks.map(k=>({tau:Number(k.tau),a:(k.a||zero()).slice(),w:(k.omega||zero()).slice()}));for(let i=0;i<out.length;i++){const k=out[i];if(!Number.isFinite(k.tau)||[k.a,k.w].some(v=>v.length!==3||!v.every(Number.isFinite))||i&&k.tau<=out[i-1].tau)throw Error('门运动需要递增的固有时及三维有限向量 a、omega');}if(m.motion.mode&& !['once','loop'].includes(m.motion.mode))throw Error('运动 mode 须为 once 或 loop');out.loop=m.motion.mode==='loop';const p=out[0],q=out.at(-1);if(out.loop){if(norm(sub(p.a,q.a))+norm(sub(p.w,q.w))>1e-12)throw Error('循环首尾的 a、omega 必须分别相同，才能光滑接续');}else if(norm(p.a)+norm(p.w)+norm(q.a)+norm(q.w)>1e-12)throw Error('单次运动首尾的 a 和 omega 必须为零，以光滑接入惯性历史');return out;}
function phase(keys,t){const start=keys[0].tau,period=keys.at(-1).tau-start,n=keys.loop?Math.floor((t-start)/period):0;return {t:t-n*period,n};}
function control(keys,t){if(!keys)return {a:zero(),w:zero(),ad:zero(),wd:zero()};if(keys.loop)t=phase(keys,t).t;else if(t<keys[0].tau||t>keys.at(-1).tau)return {a:zero(),w:zero(),ad:zero(),wd:zero()};let lo=0,hi=keys.length-1;while(hi-lo>1){const j=(lo+hi)>>1;if(keys[j].tau>t)hi=j;else lo=j;}const p=keys[lo],q=keys[hi],h=q.tau-p.tau,x=(t-p.tau)/h,s=smooth(x),d=smoothD(x)/h;return {a:mix(p.a,q.a,s),w:mix(p.w,q.w,s),ad:mul(sub(q.a,p.a),d),wd:mul(sub(q.w,p.w),d)};}
// Integral of the quintic control, exact on each interval. Rotation about a
// fixed body axis is an Abelian subgroup: no frame ODE or Newton solve needed.
function spinAngle(keys,axis,t){let angle=0;for(let i=1;i<keys.length;i++){const p=keys[i-1],q=keys[i],h=q.tau-p.tau,x=Math.max(0,Math.min(1,(t-p.tau)/h)),w=dot(p.w,axis),dw=dot(sub(q.w,p.w),axis);angle+=h*(w*x+dw*x*x*x*x*(2.5-3*x+x*x));if(t<=q.tau)break;}return angle;}
function rotate(v,axis,angle){const s=Math.sin(angle),c=Math.cos(angle);return add(add(mul(v,c),mul(cross(axis,v),s)),mul(axis,dot(axis,v)*(1-c)));}
function spinFrame(F,axis,angle){return [F[0],...F.slice(1).map((_,i)=>sum(F.slice(1),rotate([+(i===0),+(i===1),+(i===2)],axis,angle)))];}
function advanceFrame(z,F,t,h,keys){const rhs=(x,t)=>{const c=control(keys,t);return [x[1],...derivative(x.slice(1),c.a,c.w)];},X=[z,...F],shift=(X,K,s)=>X.map((v,i)=>add(v,mul(K[i],s))),a=rhs(X,t),b=rhs(shift(X,a,h/2),t+h/2),c=rhs(shift(X,b,h/2),t+h/2),d=rhs(shift(X,c,h),t+h),Y=X.map((v,i)=>add(v,mul(add(add(a[i],mul(b[i],2)),add(mul(c[i],2),d[i])),h/6)));return {z:Y[0],F:orth(Y.slice(1))};}
function inertial(m,t){const boost=root.PortalMotion.boost,v=m.velocity||zero(),F=[boost([1,0,0,0],v),...m.basis.map(e=>boost([0,...e],v))];return {z:add([0,...m.center],mul(F[0],t-(m.clock||0))),F,a:zero(),w:zero(),ad:zero(),wd:zero()};}
// Exact maximum of -a.y on the disk plus its rounded edge.
function accelerationSupport(a,radius,shape){
 return shape ? shape.R*Math.hypot(a[0],a[1])+shape.a*norm(a) : radius*norm(a);
}
class Track{
 constructor(m,radius,shape){this.m=m;this.unitC=m.unitC||1;if(m.motion?.harmonic){initHarmonicTrack(this,m,radius,shape);return;}this.keys=keysOf(m);this.active=!!this.keys?.some(k=>norm(k.a)+norm(k.w)>0);if(!this.active)return;
  this.accelSupport=Math.max(...this.keys.map(k=>accelerationSupport(k.a,radius,shape)));
  if(!(this.accelSupport<1))throw Error('门内须处处满足 1+a·y > 0；请减小平动加速度');
  // The thin scattering map needs oppositely directed normal null characteristics on the
  // disk. Both support bounds are convex in the interpolated controls (a,w).
  if(shape?.a===0 && this.keys.some(({a,w})=>[-1,1].some(sign=>
     shape.R*Math.hypot(a[0]-sign*w[1],a[1]+sign*w[0])>=1)))
    throw Error('零厚度散射要求整个门面的法向扫速低于局部光速；可设置正厚度进行超光速翻转。');
  this.loop=this.keys.loop;this.linearCenter=this.keys.every(k=>norm(k.a)===0);
  this.axialRoll=this.linearCenter&&this.keys.every(k=>k.w[0]===0&&k.w[1]===0);
  const firstKey=this.keys[0],nonzero=this.keys.find(k=>norm(k.w)>0);
  this.spinAxis=this.linearCenter&&nonzero?mul(nonzero.w,1/norm(nonzero.w)):null;
  if(this.spinAxis&&this.keys.some(k=>norm(cross(k.w,this.spinAxis))>1e-12/this.unitC))this.spinAxis=null;
  if(this.loop&&this.spinAxis&&this.keys.every(k=>k.w.every((v,j)=>v===firstKey.w[j]))){
   // An eternal uniform spin repeats after one turn. The authored keys
   // stay on m.motion for export; the renderer needs at most one turn.
   const turn=2*Math.PI/norm(firstKey.w),end=firstKey.tau+turn;
   if(end>firstKey.tau&&end<this.keys.at(-1).tau){
    this.keys=[firstKey,{...firstKey,tau:end}];this.keys.loop=true;
   }
  }
  this.start=this.keys[0].tau;this.end=this.keys.at(-1).tau;this.period=this.end-this.start;
  this.spinTotal=this.spinAxis?spinAngle(this.keys,this.spinAxis,this.end):0;
  const minInterval=Math.min(...this.keys.slice(1).map((k,i)=>k.tau-this.keys[i].tau)),rate=Math.max(...this.keys.map(k=>norm(k.a)+norm(k.w))),n=Math.ceil(this.period/Math.min(.08*this.unitC,minInterval/32,.012/Math.max(rate,1e-6/this.unitC)));if(n>30000)throw Error('一个周期的运动表超过 30000 个样本；请缩短周期或加宽过渡时间');this.dt=this.period/n;this.samples=[];
  // The edited reference event remains at its requested proper clock reading.
  const ref=m.motion.reference??(m.clock||0),ph=phase(this.keys,ref);let state=inertial(m,ref),t=ph.t;
  if(this.spinAxis){const angle=spinAngle(this.keys,this.spinAxis,ph.t)+(this.loop?ph.n*this.spinTotal:0);this.spinBase=spinFrame(state.F,this.spinAxis,-angle);}
  if(t>this.end){state.z=add(state.z,mul(state.F[0],this.end-t));t=this.end;}
  if(t<this.start){state.z=add(state.z,mul(state.F[0],this.start-t));t=this.start;}
  const count=Math.ceil(Math.abs(this.start-t)/this.dt),backStep=count?(this.start-t)/count:0;for(let i=0;i<count;i++){state=advanceFrame(state.z,state.F,t,backStep,this.keys);t+=backStep;}
  for(let j=0;j<=n;j++){t=this.start+j*this.dt;const c=control(this.keys,t);if(this.spinAxis)state={z:inertial(m,t).z,F:spinFrame(this.spinBase,this.spinAxis,spinAngle(this.keys,this.spinAxis,t))};this.samples.push({...state,...c,t});if(j<n&&!this.spinAxis)state=advanceFrame(state.z,state.F,t,this.dt,this.keys);}
  const first=this.samples[0],last=this.samples.at(-1);this.cycleDelta=sub(last.z,first.z);this.drift=this.cycleDelta.slice(1).map(x=>x/this.cycleDelta[0]);
  if(this.loop&&!this.spinAxis){const err=Math.max(...first.F.map((v,i)=>norm(sub(v,last.F[i]))));if(err>2e-7)throw Error('循环周期末未回到相同速度和朝向（标架误差 '+err.toPrecision(3)+'）。请增加返回段，或使用持续翻转／往返平动预设；不能直接重置姿态');last.F=first.F.map(v=>v.slice());for(const s of this.samples)s.z=sub(s.z,mul(this.cycleDelta,ph.n));}
  if(this.loop&&this.linearCenter){this.cycleDelta=mul(first.F[0],this.period);this.drift=first.F[0].slice(1).map(x=>x/first.F[0][0]);}
  for(const s of this.samples){s.dF=derivative(s.F,s.a,s.w);s.angle=this.spinAxis?spinAngle(this.keys,this.spinAxis,s.t):0;}
  this.bounds={lo:[Infinity,Infinity,Infinity],hi:[-Infinity,-Infinity,-Infinity],maxGamma:1};for(const s of this.samples){this.bounds.maxGamma=Math.max(this.bounds.maxGamma,s.F[0][0]);s.z.slice(1).forEach((v,j)=>{this.bounds.lo[j]=Math.min(this.bounds.lo[j],v-radius);this.bounds.hi[j]=Math.max(this.bounds.hi[j],v+radius);});}this.bounds.radius=radius;
 }
 controls(t){if(!this.harmonic)return control(this.keys,t);const u=(phase(this.keys,t).t-this.start)/this.dt,j=Math.max(0,Math.min(this.samples.length-2,Math.floor(u))),p=this.samples[j],q=this.samples[j+1],x=u-j;return {a:herm(p.a,q.a,p.ad,q.ad,this.dt,x),ad:hermD(p.a,q.a,p.ad,q.ad,this.dt,x),w:zero(),wd:zero()};}
 at(t){if(!this.active)return inertial(this.m,t);const ph=phase(this.keys,t),tt=ph.t,c=this.controls(t);if(this.spinAxis)return {z:inertial(this.m,t).z,F:spinFrame(this.spinBase,this.spinAxis,spinAngle(this.keys,this.spinAxis,tt)+ph.n*this.spinTotal),...c};const edge=!this.loop?(t<=this.start?this.samples[0]:t>=this.end?this.samples.at(-1):null):null;if(edge)return {...edge,z:add(edge.z,mul(edge.F[0],t-edge.t)),...c};const j=Math.max(0,Math.min(this.samples.length-2,Math.floor((tt-this.start)/this.dt))),p=this.samples[j],q=this.samples[j+1],x=(tt-p.t)/this.dt;return {z:add(herm(p.z,q.z,p.F[0],q.F[0],this.dt,x),mul(this.cycleDelta,ph.n)),F:orth(p.F.map((v,i)=>herm(v,q.F[i],p.dF[i],q.dF[i],this.dt,x))),...c};}
 centerAt(T){let t=this.loop?this.start+(T-this.samples[0].z[0])*this.period/this.cycleDelta[0]:(T/(inertial(this.m,0).F[0][0]))+(this.m.clock||0);for(let i=0;i<12;i++){const s=this.at(t),d=(s.z[0]-T)/s.F[0][0];t-=d;if(Math.abs(d)<1e-10)break;}return {...this.at(t),tau:t};}
 local(X){if(this.linearCenter){const F=this.samples[0].F,t=(this.m.clock||0)-md(F[0],sub(X,[0,...this.m.center])),s=this.at(t);return {tau:t,y:s.F.slice(1).map(e=>md(e,sub(X,s.z))),s};}let t=this.centerAt(X[0]).tau,s;for(let j=0;j<14;j++){s=this.at(t);const d=sub(X,s.z),y=s.F.slice(1).map(e=>md(e,d)),L=1+dot(s.a,y),res=md(s.F[0],d);if(Math.abs(res)<1e-10)return {tau:t,y,s};if(!(L>.03))break;t-=res/L;}
  s=this.at(t);const d=sub(X,s.z),y=s.F.slice(1).map(e=>md(e,d));return {tau:t,y,s,residual:Math.abs(md(s.F[0],d))};
 }
 event(t,y){const s=this.at(t);return add(s.z,sum(s.F.slice(1),y));}
}
// x(T)=A(1-cos(Omega T)) in the oscillator rest frame. Only the proper-clock
// phase needs integration; positions, boosts, acceleration and jerk are analytic.
// The renderer consumes the same uniform proper-time table as all other motions.
function initHarmonicTrack(tr,m,radius,shape){
 const spec=m.motion.harmonic,A=Number(spec.amplitude),period=Number(spec.period),start=Number(spec.tau),omega=2*Math.PI/period,beta=A*omega,b2=beta*beta;
 if(!(Number.isFinite(A)&&A>0&&Number.isFinite(period)&&period>0&&Number.isFinite(start)))throw Error('简谐振动需要正的有限振幅、周期和有限起始固有时');
 if(!(beta<1))throw Error('简谐振动最大速度 2π×振幅/周期 必须小于光速');
 if(m.motion.mode!=='loop')throw Error('简谐振动仅支持无限循环；端点加速度不为零，不能平滑接入惯性运动');
 const maxAccel=A*omega*omega*(b2<=1/3?1:2/(3*Math.sqrt(3)*beta*(1-b2)));
 if(!(accelerationSupport([0,0,maxAccel],radius,shape)<1))throw Error('简谐振动须使门内处处满足 1+a·y > 0；请减小振幅或增大周期');
 // Composite Gauss quadrature of d tau/d theta. Fixed work; no root search.
 const nodes=[.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363],weights=[.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763];
 let integral=0;for(let j=0;j<256;j++){const h=Math.PI/256,mid=(2*j+1)*h;for(let k=0;k<4;k++)for(const sign of [-1,1]){const s=Math.sin(mid+sign*h*nodes[k]);integral+=h*weights[k]*Math.sqrt(1-b2*s*s);}}
 tr.period=integral/omega;tr.start=start;tr.end=start+tr.period;tr.loop=true;tr.active=true;tr.harmonic=true;tr.linearCenter=false;tr.spinAxis=null;tr.spinTotal=0;tr.maxAccel=maxAccel;tr.accelSupport=(shape?shape.a:radius)*maxAccel;
 const n=Math.ceil(Math.max(1024/(1-b2),tr.period/(.08*tr.unitC)));if(n>30000)throw Error('简谐振动的周期或最大速度需要超过 30000 个轨迹样本；请缩短周期或降低最大速度');
 tr.dt=tr.period/n;tr.samples=[];const rate=theta=>omega/Math.sqrt(1-b2*Math.sin(theta)**2);let theta=0;
 for(let j=0;j<=n;j++){
  const angle=j===n?2*Math.PI:theta,s=j===n?0:Math.sin(angle),co=j===n?1:Math.cos(angle),v=beta*s,g=1/Math.sqrt(1-v*v),acc=A*omega*omega*co,jerk=-omega*omega*v;
  tr.samples.push({t:start+j*tr.dt,z:[angle/omega,0,0,2*A*Math.sin(angle/2)**2],F:[[g,0,0,g*v],[0,1,0,0],[0,0,1,0],[g*v,0,0,g]],a:[0,0,g**3*acc],ad:[0,0,g**4*jerk+3*g**6*v*acc*acc],w:zero(),wd:zero(),angle:0});
  if(j<n){const h=tr.dt,k1=rate(theta),k2=rate(theta+h*k1/2),k3=rate(theta+h*k2/2),k4=rate(theta+h*k3);theta+=h*(k1+2*k2+2*k3+k4)/6;}
 }
 tr.keys=tr.samples.map(s=>({tau:s.t,a:s.a,w:s.w}));tr.keys.loop=true;
 for(const s of tr.samples)s.dF=derivative(s.F,s.a,s.w);
 // Anchor at the edited event, including a reference inside an existing cycle.
 tr.cycleDelta=[period,0,0,0];const ref=m.motion.reference??m.clock??start,r=tr.at(ref),target=inertial(m,ref),map=v=>sum(target.F,[-md(r.F[0],v),...r.F.slice(1).map(e=>md(e,v))]);
 for(const s of tr.samples){s.z=add(target.z,map(sub(s.z,r.z)));s.F=s.F.map(map);s.dF=derivative(s.F,s.a,s.w);}
 tr.cycleDelta=map([period,0,0,0]);tr.drift=tr.cycleDelta.slice(1).map(x=>x/tr.cycleDelta[0]);
 tr.bounds={lo:[Infinity,Infinity,Infinity],hi:[-Infinity,-Infinity,-Infinity],maxGamma:1};for(const s of tr.samples){tr.bounds.maxGamma=Math.max(tr.bounds.maxGamma,s.F[0][0]);s.z.slice(1).forEach((v,j)=>{tr.bounds.lo[j]=Math.min(tr.bounds.lo[j],v-radius);tr.bounds.hi[j]=Math.max(tr.bounds.hi[j],v+radius);});}tr.bounds.radius=radius;
}
// rho fixes the acceleration potential; Z is the shift one-form zeta, not
// d(rho) on the rim. Its bb' coefficient is required for C1 face/rim gluing.
function base(g,chart,q){const rim=chart===3,s=rim?q[0]:q[2],sg=chart===2?-1:1,si=rim?0:2;
 let y,D,Z,sc,dZ=Array.from({length:3},()=>Array.from({length:3},zero)),dg=Array.from({length:3},zero);
 if(!rim){y=[q[0],q[1],sg*s];D=Z=[[1,0,0],[0,1,0],[0,0,sg]];sc=[1,1,1];}
 else{const p=Math.sin(s/g.h),c=Math.cos(s/g.h),b=g.a-g.h*c,pp=c/g.h,cb=Math.cos(q[1]),sb=Math.sin(q[1]),er=[Math.cos(q[2]),Math.sin(q[2]),0],ef=[-er[1],er[0],0],vec=(r,z)=>[r*er[0],r*er[1],z],r=g.R+b*cb;
  y=vec(r,s*sb);D=[vec(p*cb,sb),vec(-b*sb,s*cb),mul(ef,r)];Z=[D[0],vec(-b*sb,b*p*cb),D[2]];sc=[1,Math.abs(b),Math.abs(r)];
  dZ[0]=[vec(pp*cb,0),vec(-p*sb,(p*p+b*pp)*cb),mul(ef,p*cb)];
  dZ[1]=[vec(-p*sb,cb),vec(-b*cb,-b*p*sb),mul(ef,-b*sb)];
  dZ[2]=[mul(ef,p*cb),mul(ef,-b*sb),mul(er,-r)];
  dg[0]=[0,2*b*p,2*r*p*cb];dg[1]=[0,0,-2*r*b*sb];
 }
 const x=Math.max(0,Math.min(1,(s+g.L)/(2*g.L)));return {y,D,Z,dZ,dg,sc,f:smooth(x),df:smoothD(x)/(2*g.L),si};}
function data(g,pair,t){const values=[0,1].map(side=>{const i=2*pair+side,s=g.proper.tracks[i].controls(t),gl=root.PortalGluing.forMouth(g.mouths,i),det=i%2?(gl.handedness==='preserve'?-1:1):1,vec=v=>g.gluingVector(i,v,true);return {a:vec(s.a),w:mul(vec(s.w),det),ad:vec(s.ad),wd:mul(vec(s.wd),det)};});return values;}
function unfold(c,side){if(side)return c;const polar=v=>[v[0],v[1],-v[2]],axial=v=>[-v[0],-v[1],v[2]];return {...c,a:polar(c.a),w:axial(c.w),ad:polar(c.ad||zero()),wd:axial(c.wd||zero())};}
function admMetric(b,N,W,dN,dW){
 if(!Number.isFinite(N))throw Error('测地线积分产生非有限数值');
 const N2=N*N,sc2=b.sc.map(x=>x*x),B=b.Z.map(z=>dot(W,z)),beta=B.map((x,i)=>x/sc2[i]);if(!(N>0))throw Error('运动门度规失去洛伦兹号差');
 const dB=[b.Z.map(z=>dot(dW[0],z)),...dW.slice(1).map((v,j)=>b.Z.map((z,i)=>dot(v,z)+dot(W,b.dZ[j][i])))],dg=[zero(),...b.dg],dA=dN.map((v,j)=>-2*N*v+2*dot(beta,dB[j])-dot(beta.map(x=>x*x),dg[j]));
 const solve=p=>{const t=(dot(beta,p.slice(1))-p[0])/N2;return [t,...p.slice(1).map((x,i)=>x/sc2[i]-beta[i]*t)];};
 const lower=k=>{const t=k[0],v=k.slice(1),lo=[.5*dA[0]*t*t+dot(dA.slice(1),v)*t+v.reduce((s,x,i)=>s+x*dot(dB[i+1],v),0)];for(let j=0;j<3;j++)lo.push((dB[0][j]-.5*dA[j+1])*t*t+t*v.reduce((s,x,i)=>s+x*(dB[i+1][j]-dB[j+1][i]),0)+v[j]*v.reduce((s,x,i)=>s+x*dg[i+1][j],0)-.5*dot(dg[j+1],v.map(x=>x*x)));return lo;};
 const G=Array.from({length:4},()=>Array(4).fill(0));G[0][0]=-N2+dot(B,beta);for(let i=0;i<3;i++){G[0][i+1]=G[i+1][0]=B[i];G[i+1][i+1]=sc2[i];}
 return {b,L:N,N,beta,normalW:beta[b.si],solve,g:G,gamma:k=>solve(lower(k)),toCoord:k=>{const t=k[0]/N;return [t,...k.slice(1).map((v,i)=>v/b.sc[i]-beta[i]*t)];},toFrame:k=>[N*k[0],...k.slice(1).map((v,i)=>b.sc[i]*(v+beta[i]*k[0]))]};
}
function metric(g,st,t){const b=base(g,st.chart,st.q),d=data(g,st.pair||0,t).map(unfold),a=mix(d[0].a,d[1].a,b.f),w=mix(d[0].w,d[1].w,b.f),ad=mix(d[0].ad,d[1].ad,b.f),wd=mix(d[0].wd,d[1].wd,b.f);
 const dN=[dot(ad,b.y),...b.D.map((v,i)=>dot(a,v)+(i===b.si?b.df*dot(sub(d[1].a,d[0].a),b.y):0))],dW=[cross(wd,b.y),...b.D.map((v,i)=>add(cross(w,v),i===b.si?mul(cross(sub(d[1].w,d[0].w),b.y),b.df):zero()))];
 return admMetric(b,1+dot(a,b.y),cross(w,b.y),dN,dW);
}

const movingMouths=mouths=>(mouths||[]).some(m=>m.motion?.harmonic||m.motion?.keys?.some(k=>[...(k.a||[]),...(k.omega||[])].some(v=>v!==0)));
function normalizeShape(p,mouths){if(p.a>0&&p.h>0&&movingMouths(mouths))p.h=2*p.a/Math.PI;return p;}
function setup(g){if(g.proper?.source===g.mouths&&g.proper.R===g.R&&g.proper.a===g.a&&g.proper.h===g.h)return g.proper;normalizeShape(g,g.mouths);g.L=Math.PI*g.h/2;const key=JSON.stringify([g.R,g.a,g.h,g.mouths]);const tracks=g.mouths.map(m=>new Track(m,g.R+g.a,g)),moving=tracks.some(t=>t.active),thin=g.a===0&&g.h===0,active=moving||thin;if(moving&&!thin&&!(g.h>0&&g.h<g.a))throw Error('动态固有时门须满足 a>0、h=2a/π，或 a=h=0');const pairs=Array.from({length:tracks.length/2},(_,i)=>tracks[2*i].active||tracks[2*i+1].active);
 const steady=t=>!t.active||(!t.harmonic&&t.loop&&t.keys.every(k=>k.a.every((v,j)=>v===t.keys[0].a[j])&&k.w.every((v,j)=>v===t.keys[0].w[j])));
 const stationary=pairs.map((_,i)=>steady(tracks[2*i])&&steady(tracks[2*i+1]));
 root.ProperPortal.release?.(g.proper);g.proper={source:g.mouths,R:g.R,a:g.a,h:g.h,key,tracks,active,moving,thin,pairs,stationary,texture:null};root.ProperPortal.install?.(g);return g.proper;}
root.ProperPortal={add,sub,mul,dot,norm,md,cross,sum,orth,derivative,herm,hermD,control,Track,inertial,base,data,unfold,admMetric,metric,setup,movingMouths,normalizeShape};
})(globalThis);
