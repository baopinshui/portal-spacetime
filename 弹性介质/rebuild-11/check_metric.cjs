const assert=require('assert'),fs=require('fs'),{c,P}=require('../tests/proper-runtime.cjs')();
const I=[[1,0,0],[0,1,0],[0,0,1]],mouths=[{center:[-10,0,0],basis:I,gluing:{handedness:'preserve',twist:0}},{center:[10,0,0],basis:I}];
const g=new c.PortalGeometry({R:2,a:.3,h:.6/Math.PI,mouths});P.setup(g);g.gluingVector=(i,v)=>v.slice();
let worst=0,count=0;
for(const speed of [.4,.5])for(const radius of [2,3,6])for(const s of [-.5,-.3,-.2,0,.2,.3,.5])for(const x of [-.6,.4,1.2]){
 const ac=-speed*speed/(radius*(1-speed*speed)),wc=-speed/(radius*(1-speed*speed));
 g.proper.tracks[0].controls=()=>({a:[0,0,0],w:[0,0,0],ad:[0,0,0],wd:[0,0,0]});
 g.proper.tracks[1].controls=()=>({a:[ac,0,0],w:[0,-wc,0],ad:[0,0,0],wd:[0,0,0]});
 const st={chart:1,q:[x,.17,s]},m=P.metric(g,st,0),z=Math.max(0,Math.min(1,(s+.3)/.6)),f=z*z*z*(10-15*z+6*z*z),N=1+ac*f*x,b=[wc*f*s,0,-wc*f*x];
 worst=Math.max(worst,Math.abs(m.N-N),...b.map((v,i)=>Math.abs(v-m.beta[i])));count++;
 assert(worst<1e-12,JSON.stringify({mN:m.N,N,b,beta:m.beta}));
}
fs.writeFileSync(__dirname+'/metric-verification.json',JSON.stringify({samples:count,maxDifference:worst,source:'current proper-portal/core.js used in v3.3',metric:'common-motion-flat'},null,2));console.log('PASS',count,worst);
