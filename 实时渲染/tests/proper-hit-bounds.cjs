const fs=require('fs'),vm=require('vm'),assert=require('assert');
const src=fs.readFileSync('proper-portal/app.js','utf8');
const bound=vm.runInNewContext(src.slice(src.indexOf('function properControlBounds'),src.indexOf('function syncProperTexture'))+';properControlBounds');
let seed=83729;const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)*2-1;
let checked=0;
for(let trial=0;trial<100;trial++){
 const samples=Array.from({length:5},()=>Object.fromEntries(['a','ad','w','wd'].map(k=>[k,Array.from({length:3},random)]))),h=.01+Math.abs(random()),b=bound({active:true,samples,dt:h});
 for(let i=1;i<samples.length;i++)for(let k=0;k<2;k++)for(let j=0;j<=40;j++){
  const s=j/40,p=samples[i-1],q=samples[i],v=k?'w':'a',d=k?'wd':'ad';
  const value=p[v].map((x,n)=>(2*s**3-3*s*s+1)*x+(s**3-2*s*s+s)*h*p[d][n]+(-2*s**3+3*s*s)*q[v][n]+(s**3-s*s)*h*q[d][n]);
  const derivative=p[v].map((x,n)=>(6*s*s-6*s)*x/h+(3*s*s-4*s+1)*p[d][n]+(-6*s*s+6*s)*q[v][n]/h+(3*s*s-2*s)*q[d][n]);
  assert(Math.hypot(...value)<=b[k]);assert(Math.hypot(...derivative)<=b[k+2]);checked++;
 }
}
console.log('PASS cubic control and derivative hull bounds',checked);
// Independent check along actual four-dimensional trajectories: the entire
// proposed flight interval must remain on the exterior side of the support.
const {c,P}=require('./proper-runtime.cjs')(),I=[[1,0,0],[0,1,0],[0,0,1]];
const g=new c.PortalGeometry({R:2,a:.3,h:.12,mouths:[{center:[-10,0,0],basis:I},{center:[10,0,0],basis:I,motion:{keys:[{tau:0},{tau:3,a:[.018,-.012,.02],omega:[.05,.1,-.04]},{tau:7,a:[-.02,.014,-.01],omega:[-.04,.06,.07]},{tau:10}]}}]});P.setup(g);
const tr=g.proper.tracks[1],[A,W,Ad,Wd]=bound(tr),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
let worst=0;
for(let j=0;j<1000;j++){
 const t=5+4*random(),s=tr.at(t),q=[random()*2.6,random()*2.6,.3+Math.abs(random())],ev=g.worldEvent(1,t,q),X=[ev.time,...ev.q],r=[random()*1.5,random(),random(),random()],K=s.F[0].map((_,i)=>s.F.reduce((v,f,k)=>v+f[i]*r[k],0));
 const tau=r[0]/(1+dot(s.a,q)),rotation=cross(s.w,q),v=r.slice(1).map((x,i)=>x-rotation[i]*tau),rho=Math.hypot(q[0],q[1]),dr=Math.max(rho-2,0),distance=Math.hypot(dr,q[2]),d=distance-.3,n=[dr*q[0]/rho/distance,dr*q[1]/rho/distance,q[2]/distance],b=dot(n,v);
 const margin=.25*2.3,Q=norm(q)+margin,L=1-A*Q,E=norm(r),emax=1.125*E,V=emax*(1+W*Q/L),ts=emax/L,tt=ts*(2*A*V+(A*W+Ad)*Q*ts)/L,M=1.02*((A*(1+A*Q)+(W*W+Wd)*Q)*ts*ts+2*W*V*ts+W*Q*tt),limit=Math.min(.5/norm(K),margin/V,.1*L/(A*E)),root=Math.sqrt(b*b+2*M*d),span=.95*Math.min(limit,b>0?(root+b)/M:2*d/(root-b));
 for(let k=1;k<=8;k++){const y=tr.local(X.map((x,i)=>x+span*k/8*K[i])).y,support=d+dot(n,y.map((x,i)=>x-q[i]));worst=Math.min(worst,support);assert(support>=-1e-8,{j,k,support});}
}
console.log('PASS exterior supporting-plane intervals on varying accelerated/rotating trajectory',{rays:1000,checks:8000,worst});
