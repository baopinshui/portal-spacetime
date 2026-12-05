// PROPER_CLOCK_UPGRADE
/* Dynamic extension of portal_realtime_v3_3.html. c=1; coordinates (t,u,v,s).
 * Face charts: (u,v)=(x,y). Rim: (u,v)=(beta,phi).
 * No ambient intersections identify sheets. External space is Minkowski.
 */
(function(root){'use strict';
const PI=Math.PI,TAU=2*PI;
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.sqrt(dot(a,a));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>mul(a,1/Math.max(norm(a),1e-30));
const smooth=x=>x*x*x*(10+x*(-15+6*x)),dsmooth=x=>30*x*x*(1-x)*(1-x),ddsmooth=x=>60*x*(1-x)*(1-2*x),integral=x=>x*x*x*x*(2.5+x*(-3+x));
const cfg={R:2,a:.3,h:.12,omega:.14,amplitude:1.5,frequency:.16,rampTurns:2,step:.08,budget:768};
function motion(t,c=cfg){const w=c.omega,cr=8*PI/w,br=8*PI/w,ar=2*TAU*c.rampTurns/w,P=2*(cr+br+ar);let z=((t+4*PI/w)%P+P)%P,th=-4*PI;
 const parts=[[cr,w,w],[br,w,0],[ar,0,-w],[cr,-w,-w],[br,-w,0],[ar,0,w]];
 for(let i=0;i<parts.length;i++){const [D,v0,v1]=parts[i];if(z<=D||i===parts.length-1){const x=Math.max(0,Math.min(1,z/D));return {theta:th+D*(v0*x+(v1-v0)*integral(x)),speed:v0+(v1-v0)*smooth(x),accel:(v1-v0)*dsmooth(x)/D,phase:i,period:P};}th+=D*(v0+v1)/2;z-=D;}
}
function blend(s,c=cfg){const L=PI*c.h/2,x=Math.max(0,Math.min(1,(s+L)/(2*L)));return [smooth(x),dsmooth(x)/(2*L),ddsmooth(x)/(4*L*L)];}
function qb(a,b,y){const av=a.slice(1),bv=b.slice(1);return add(add(mul(y,a[0]*b[0]-dot(av,bv)),add(mul(av,dot(bv,y)),mul(bv,dot(av,y)))),add(mul(cross(bv,y),a[0]),mul(cross(av,y),b[0])));}
function quaternion(kind,f,fp,fpp,m){let q,qf,qff,qt,qft,qtt;const th=m.theta;
 if(kind===1){const A=(1-Math.cos(PI*f))/2,C=Math.sin(PI*f)/2,Af=PI*C,Aff=PI*PI*Math.cos(PI*f)/2,Cf=PI*Math.cos(PI*f)/2,Cff=-PI*PI*C,z=th/2,co=Math.cos(z),si=Math.sin(z),b=1-co;
 q=[1-A*b,C*b,A*si,C*si];qf=[-Af*b,Cf*b,Af*si,Cf*si];qff=[-Aff*b,Cff*b,Aff*si,Cff*si];qt=[-A*si/2,C*si/2,A*co/2,C*co/2];qtt=[-A*co/4,C*co/4,-A*si/4,-C*si/4];qft=[-Af*si/2,Cf*si/2,Af*co/2,Cf*co/2];
 }else{const z=f*th/2,co=Math.cos(z),si=Math.sin(z),a=[-si,0,co,0];q=[co,0,si,0];qf=mul(a,th/2);qff=mul(q,-th*th/4);qt=mul(a,f/2);qtt=mul(q,-f*f/4);qft=add(mul(a,.5),mul(q,-f*th/4));}
 return {q,t:mul(qt,m.speed),s:mul(qf,fp),tt:add(mul(qtt,m.speed*m.speed),mul(qt,m.accel)),ss:add(mul(qff,fp*fp),mul(qf,fpp)),ts:mul(qft,fp*m.speed)};
}
function ry(y,th){const a=Math.cos(th),b=Math.sin(th);return [a*y[0]+b*y[2],y[1],-b*y[0]+a*y[2]];}
const J=y=>[y[2],0,-y[0]];
function base(z,chart,c=cfg,extended=false){const [t,u,v,s]=z,L=PI*c.h/2;let b,S,C,w,ws,wss,bss;
 if(extended&&Math.abs(s)>L){const k=Math.sign(s);b=c.a+k*(s-k*L);S=k;C=0;w=k*c.h;ws=0;wss=0;bss=0;}
 else{C=Math.cos(s/c.h);S=Math.sin(s/c.h);b=c.a-c.h*C;w=c.h*S;ws=C;wss=-S/c.h;bss=C/c.h;}
 let y,du,dv,ds,uu,uv,us,vv,vs,ss;
 if(chart!==3){const sig=chart===2?-1:1;y=[u,v,sig*b];du=[1,0,0];dv=[0,1,0];ds=[0,0,sig*S];uu=uv=us=vv=vs=[0,0,0];ss=[0,0,sig*bss];}
 else{const cb=Math.cos(u),sb=Math.sin(u),cp=Math.cos(v),sp=Math.sin(v),A=c.R+b*cb;y=[A*cp,A*sp,b*sb];du=[-b*sb*cp,-b*sb*sp,b*cb];dv=[-A*sp,A*cp,0];ds=[S*cb*cp,S*cb*sp,S*sb];uu=[-b*cb*cp,-b*cb*sp,-b*sb];uv=[b*sb*sp,-b*sb*cp,0];us=[-S*sb*cp,-S*sb*sp,S*cb];vv=[-A*cp,-A*sp,0];vs=[-S*cb*sp,S*cb*cp,0];ss=[bss*cb*cp,bss*cb*sp,bss*sb];}
 return {y,du,dv,ds,uu,uv,us,vv,vs,ss,w,ws,wss};
}
function inverse(a){const n=a.length,A=a.map((r,i)=>[...r,...r.map((_,j)=>+(i===j))]);for(let k=0;k<n;k++){let p=k;for(let i=k+1;i<n;i++)if(Math.abs(A[i][k])>Math.abs(A[p][k]))p=i;if(Math.abs(A[p][k])<1e-16)throw Error('度规退化');[A[p],A[k]]=[A[k],A[p]];const d=A[k][k];for(let j=0;j<2*n;j++)A[k][j]/=d;for(let i=0;i<n;i++)if(i!==k){const d=A[i][k];for(let j=0;j<2*n;j++)A[i][j]-=d*A[k][j];}}return A.map(r=>r.slice(n));}
const mv=(a,x)=>a.map(r=>dot(r,x));
// Exact prescribed lab trajectory z=D sin(Omega T); proper clock is evaluated
// by a convergent binomial integral, not by accumulating displacement history.
function properClock(T,c=cfg){const beta=c.amplitude*c.frequency,b2=beta*beta;if(b2===0)return T;const theta=c.frequency*T,cycles=Math.floor(theta/(2*PI)),x=theta-cycles*2*PI,s=Math.sin(x),co=Math.cos(x);let I=x,mean=1,total=x,rate=1,power=co,coefficient=1,bpower=1;for(let n=1;n<=18;n++){I=s*power/(2*n)+(2*n-1)/(2*n)*I;mean*=(2*n-1)/(2*n);coefficient*=(n-1.5)/n;bpower*=b2;total+=coefficient*bpower*I;rate+=coefficient*bpower*mean;power*=co*co;}return (total+cycles*2*PI*rate)/c.frequency;}
function harmonic(T,c=cfg){const p=c.frequency*T,d=c.amplitude*Math.sin(p),v=c.amplitude*c.frequency*Math.cos(p),acc=-c.frequency*c.frequency*d,j=-c.frequency*c.frequency*v,g=1/Math.sqrt(1-v*v);return {T,tau:properClock(T,c),d,v,g,a:g*g*g*acc,ad:g**4*j+3*g**6*v*acc*acc};}
function harmonicAtTau(tau,c=cfg){if(c.frequency===0||c.amplitude===0)return harmonic(tau,c);let T=tau/(properClock(2*PI/c.frequency,c)*c.frequency/(2*PI));for(let i=0;i<7;i++){const s=harmonic(T,c),delta=(s.tau-tau)*s.g;T-=delta;if(Math.abs(delta)<1e-12)break;}return harmonic(T,c);}
function properLocal(T,p,c=cfg){let t=T;for(let i=0;i<12;i++){const s=harmonic(t,c),dz=p[2]+13-s.d,res=t-T+s.v*dz,acc=s.a/(s.g**3),der=1-s.v*s.v+acc*dz,dt=res/der;t-=dt;if(Math.abs(dt)<1e-12)break;}const s=harmonic(t,c);return {time:s.tau,q:[p[0]-12,p[1],s.g*(p[2]+13-s.d-s.v*(T-t))],s};}
function properWorld(tau,p,c=cfg){const s=harmonicAtTau(tau,c);return {time:s.T+s.g*s.v*p[2],q:[12+p[0],p[1],-13+s.d+s.g*p[2]]};}
function properLocalK(e,k){const {s,q}=e;return [s.g*(k[0]-s.v*k[3])/(1+s.a*q[2]),k[1],k[2],s.g*(k[3]-s.v*k[0])];}
function properWorldK(tau,p,k,c=cfg){const s=harmonicAtTau(tau,c),t=(1+s.a*p[2])*k[0];return [s.g*(t+s.v*k[3]),k[1],k[2],s.g*(s.v*t+k[3])];}

function geometry(kind,z,chart=1,c=cfg,extended=false){const b=base(z,chart,c,extended),[f,fp,fpp]=blend(z[3],c),m=motion(z[0],c),zero=[0,0,0],qj=quaternion(kind,f,fp,fpp,m);let E,Y,timeScale=1;
 const rot=y=>qb(qj.q,qj.q,y),rt=y=>mul(qb(qj.q,qj.t,y),2),rs=y=>mul(qb(qj.q,qj.s,y),2);
 if(kind<2){Y=[...rot(b.y),b.w];E=[[...rt(b.y),0],[...rot(b.du),0],[...rot(b.dv),0],[...add(rot(b.ds),rs(b.y)),b.ws]];}
 else if(kind===2){Y=[...b.y,b.w];E=[[...mul(J(b.y),f*m.speed),0],[...b.du,0],[...b.dv,0],[...b.ds,b.ws]];}
 else{const H=harmonicAtTau(z[0],c);timeScale=1+f*H.a*b.y[2];Y=[...b.y,b.w];E=[[0,0,0,0],[...b.du,0],[...b.dv,0],[...b.ds,b.ws]];}
 const g=E.map((a,i)=>E.map((b,j)=>dot(a,b)-(i===0&&j===0?timeScale*timeScale:0))),inv=inverse(g);
 function gamma(k){const [kt,ku,kv,ks]=k,yd=add(add(mul(b.du,ku),mul(b.dv,kv)),mul(b.ds,ks));let ydd=add(add(mul(b.uu,ku*ku),mul(b.vv,kv*kv)),mul(b.ss,ks*ks));ydd=add(ydd,mul(add(add(mul(b.uv,ku*kv),mul(b.us,ku*ks)),mul(b.vs,kv*ks)),2));let B,lower;
 if(kind<2){const qd=add(mul(qj.t,kt),mul(qj.s,ks)),qdd=add(add(mul(qj.tt,kt*kt),mul(qj.ts,2*kt*ks)),mul(qj.ss,ks*ks));const v=add(add(rot(ydd),mul(qb(qj.q,qd,yd),4)),add(mul(qb(qd,qd,b.y),2),mul(qb(qj.q,qdd,b.y),2)));B=[...v,b.wss*ks*ks];lower=E.map(e=>dot(e,B));}
 else if(kind===3){const H=harmonicAtTau(z[0],c),Li=[f*H.a*b.du[2],f*H.a*b.dv[2],f*H.a*b.ds[2]+fp*H.a*b.y[2]],Lt=f*H.ad*b.y[2];B=[...ydd,b.wss*ks*ks];lower=E.map(e=>dot(e,B));lower[0]-=timeScale*(Lt*kt*kt+2*dot(Li,[ku,kv,ks])*kt);for(let i=0;i<3;i++)lower[i+1]+=timeScale*Li[i]*kt*kt;}
 else{const Wd=add(mul(J(yd),f*m.speed),mul(J(b.y),fp*m.speed*ks)),Wt=mul(J(b.y),f*m.accel);B=[...add(ydd,mul(add(mul(Wt,kt),Wd),kt)),b.wss*ks*ks];const K=E.reduce((v,e,i)=>add(v,mul(e,k[i])),[0,0,0,0]);lower=E.map(e=>dot(e,B));lower[0]+=dot([...Wd,0],K);[b.du,b.dv,b.ds].forEach((v,i)=>{const Wi=add(mul(J(v),f*m.speed),mul(J(b.y),i===2?fp*m.speed:0));lower[i+1]-=kt*dot([...Wi,0],K);});}
 return mv(inv,lower);
 }
 return {g,inv,E,Y,gamma,b,m,timeScale,lapse:Math.sqrt(-1/inv[0][0])};
}
function inner(g,a,b){return dot(a,mv(g,b));}
function acceleration(kind,z,v,c=cfg){const G=geometry(kind,z,1,c,true),k=[1,...v],a=G.gamma(k);return {a:v.map((x,i)=>-a[i+1]+x*a[0]),G};}
function tidal(kind,z,v,c=cfg){const G=geometry(kind,z,1,c,true),v4=[1,...v],n=-inner(G.g,v4,v4);if(n<=0)return null;const U=mul(v4,1/Math.sqrt(n)),e=[];
 for(let i=1;i<4;i++){let x=[0,0,0,0];x[i]=1;x=add(x,mul(U,inner(G.g,x,U)));for(const a of e)x=sub(x,mul(a,inner(G.g,x,a)));e.push(mul(x,1/Math.sqrt(inner(G.g,x,x))));}
 const bil=(H,a,b)=>mul(sub(sub(H.gamma(add(a,b)),H.gamma(a)),H.gamma(b)),.5),Guu=G.gamma(U),step=2e-4*Math.min(1,c.h);
 const derivative=(d,a,b)=>{const eps=step/Math.max(1,norm(d)),gp=geometry(kind,add(z,mul(d,eps)),1,c,true),gm=geometry(kind,sub(z,mul(d,eps)),1,c,true);return mul(sub(bil(gp,a,b),bil(gm,a,b)),1/(2*eps));};
 const cols=e.map(x=>{const Gux=bil(G,U,x);return add(sub(derivative(x,U,U),derivative(U,U,x)),sub(bil(G,x,Guu),bil(G,U,Gux)));}),T=e.map(a=>cols.map(b=>inner(G.g,a,b)));let antisym=0;for(let i=0;i<3;i++)for(let j=0;j<i;j++){antisym=Math.max(antisym,Math.abs(T[i][j]-T[j][i]));T[i][j]=T[j][i]=(T[i][j]+T[j][i])/2;}return {T,e,U,norm:Math.sqrt(T.flat().reduce((a,x)=>a+x*x,0)),antisym};
}
function mouth(pair,side,t,c=cfg){const centers=[[-12,0,0],[-5,0,0],[5,0,0],[12,0,0],[-12,0,-13],[-5,0,-13],[5,0,-13],[12,0,-13]],p=centers[pair*2+side].slice(),m=motion(t,c);if(pair===3&&side)p[2]+=c.amplitude*Math.sin(c.frequency*t);return {center:p,angle:side&&pair<3?m.theta:0,speed:side&&pair<3?m.speed:0,velocity:pair===3&&side?[0,0,c.amplitude*c.frequency*Math.cos(c.frequency*t)]:[0,0,0]};}
function worldPoint(pair,q,t,c=cfg){const L=PI*c.h/2,side=q[2]>0?1:0,k=side?1:-1,m=mouth(pair,side,t,c),r=[q[0],q[1],c.a+k*(q[2]-k*L)];return pair===3&&side?properWorld(t,r,c).q:add(m.center,ry(r,m.angle));}
function metricDerivative(kind,z,chart,c=cfg,extended=false){return z.map((_,i)=>{const ep=1e-5,p=z.slice(),m=z.slice();p[i]+=ep;m[i]-=ep;const a=geometry(kind,p,chart,c,extended).g,b=geometry(kind,m,chart,c,extended).g;return a.map((r,j)=>r.map((x,k)=>(x-b[j][k])/(2*ep)));});}
root.DynamicPortal={properClock,harmonic,harmonicAtTau,properLocal,properWorld,properLocalK,properWorldK,cfg,PI,TAU,add,sub,mul,dot,norm,cross,unit,mv,inverse,inner,smooth,motion,blend,quaternion,qb,ry,J,base,geometry,acceleration,tidal,mouth,worldPoint,metricDerivative};
})(typeof window==='undefined'?globalThis:window);
