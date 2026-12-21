const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync('portal_realtime_v3_3.html','utf8'),c=vm.createContext({console,Blob,TextEncoder});
for(const s of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(s=>!/x-shader/.test(s[1])).slice(0,-1))vm.runInContext(s[2],c);
const I=[[1,0,0],[0,1,0],[0,0,1]],P=c.ProperPortal;
const make=(a,h)=>new c.PortalGeometry({R:2,a,h,mouths:[{center:[-7,0,0],basis:I,gluing:{handedness:'flip'}},{center:[7,0,0],basis:I}]});
const norm=v=>Math.hypot(...v),diff=(a,b)=>norm(a.map((v,i)=>v-b[i]));
const V=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],results=[];
// A collapsed channel identifies the entire rounded mouth, not just its face.
for(const beta of [-1.3,-.4,0,.7,1.4]){
 const a=.3,g=make(a,0);P.setup(g);const n=[Math.cos(beta),0,Math.sin(beta)],t=[-Math.sin(beta),0,Math.cos(beta)],pos=[2+a*n[0],0,a*n[2]],K=[1,...n.map((v,i)=>-.8*v+.2*t[i]+(i===1?.1:0))],hit={i:0,p:pos,face:0,localTime:0};
 const out=P.crossThin(g,hit,K,V),expected=[1,...n.map((v,i)=>.8*v+.2*t[i]+(i===1?.1:0))];assert(diff(out.k,expected)<1e-12);
 assert(diff(out.state.q,[7+pos[0],0,pos[2]])<1e-12);
 for(let j=0;j<4;j++)for(let k=0;k<4;k++)assert(Math.abs(P.md(out.vectors[j],out.vectors[k])-(j===k?(j===0?-1:1):0))<1e-12);
 const errors=[];
 for(const h of [.001,.0001,.00001]){const f=make(a,h);P.setup(f);const start=f._enter4(hit,K,V),r=f.advance4(start.state,start.time,start.k,5*h,start.vectors);assert(r.ok,r.reason);assert.equal(r.state.chart,0);errors.push(diff(r.k,out.k));}
 assert(errors.at(-1)<.0002);results.push({case:'collapsed-rim',beta,errors});
}
// a=0 retains the full face transit and its proper travel time, from either side.
for(const sign of [-1,1]){
 const g=make(0,.4);P.setup(g);const from={chart:0,q:[-7+.2,.1,sign]},k=[1,0,0,-sign],r=g.advance4(from,0,k,2+Math.PI*.4,V);
 assert(r.ok,r.reason);assert.equal(r.state.chart,0);assert(diff(r.state.q,[7+.2,.1,sign])<1e-9);assert(Math.abs(r.time-(2+Math.PI*.4))<1e-9);assert.equal(r.transitions,2);
 results.push({case:'zero-exterior-face',sign,time:r.time});
}
// Enter the negative-b rim from a face near its seam. Compare to a→0+.
for(const s of [-.62,-.5,0,.5,.62]){
 const g=make(0,.4);P.setup(g);g.stepAngle=.008;const start={chart:1,q:[1.99,0,s]},k=[1,.8,.1,.1],r=g.advance4(start,0,k,.25,V);assert(r.ok,JSON.stringify({s,r}));
 const errors=[];for(const a of [.001,.0001,.00001]){const f=make(a,.4);P.setup(f);f.stepAngle=.008;const q=f.advance4(start,0,k,.25,V);assert(q.ok,JSON.stringify({a,s,q}));const A=g.canonical(r.state),B=f.canonical(q.state);assert.equal(A.chart,B.chart);errors.push(diff(A.q,B.q)+diff(r.k,q.k));}
 assert(errors.at(-1)<.003,JSON.stringify({s,errors}));results.push({case:'zero-exterior-rim',s,errors});
}
fs.writeFileSync('tests/artifacts/degenerate-geometry.json',JSON.stringify(results,null,2));console.log('PASS',JSON.stringify(results));
module.exports={c,P,make};

