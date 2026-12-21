// Verify the independent Python planar RHS against the renderer's full metric.
const fs=require('fs'),path=require('path'),assert=require('assert'),{c,P}=require('./proper-runtime.cjs')();
const report=JSON.parse(fs.readFileSync(path.join(__dirname,'../proper-portal/common-flat-critical-estimates.json'),'utf8'));
const I=[[1,0,0],[0,1,0],[0,0,1]],R=[[-1,0,0],[0,1,0],[0,0,-1]];let worst=0;
for(const r of report.kernelSamples){
 const sign=r.destination==='static'?0:r.destination==='opposite'?-1:1;
 const mouths=[{center:[-10,0,0],basis:I,gluing:{handedness:'preserve',twist:0}},{center:[10,0,0],basis:R}];
 const g=new c.PortalGeometry({R:1,a:Math.PI*r.h/2,h:r.h,mouths});P.setup(g);
 for(const i of [0,1])g.proper.tracks[i].controls=t=>({a:[0,0,0],ad:[0,0,0],w:[(i?-sign:1)*(r.omega+r.beta*t),0,0],wd:[(i?-sign:1)*r.beta,0,0]});
 const [t,b,s,d,pb,ps]=r.y,z=[r.h*t,0,b,r.h*s],p=[-1-d,0,pb,ps],chart=r.e>0?1:2;
 const metric=z=>P.metric(g,{chart,q:z.slice(1)},z[0]),H=z=>.5*P.dot(p,metric(z).solve(p));
 const v=metric(z).solve(p),dp=z.map((_,i)=>{const dz=i===3?r.h*2e-5:2e-6,a=z.slice(),b=z.slice();a[i]+=dz;b[i]-=dz;return -(H(a)-H(b))/(2*dz);});
 const actual=[v[0],r.h*v[2],v[3],-r.h*dp[0],r.h*dp[2],r.h*dp[3]];
 for(let i=0;i<6;i++){const error=Math.abs(actual[i]-r.derivative[i])/Math.max(1,Math.abs(actual[i]));worst=Math.max(worst,error);assert(error<3e-7,JSON.stringify({r,i,actual:actual[i],python:r.derivative[i],error}));}
 // With N=1, p_space=0 has exactly constant Hamiltonian everywhere.
 for(const offset of [-.01,0,.01]){const Z=z.slice();Z[0]+=offset;const k=metric(Z).solve([-1,0,0,0]);assert.equal(k[0],1);}
}
console.log('PASS independent planar Hamilton RHS against current full metric',{cases:report.kernelSamples.length,worst});
