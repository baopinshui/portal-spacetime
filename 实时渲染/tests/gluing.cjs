const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8');
const scripts=[...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).map(m=>m[2]);
const c=vm.createContext({console,Blob,TextEncoder});for(const code of scripts.slice(0,-1))vm.runInContext(code,c);
const W=c.ClockWorldlines,G=c.PortalGluing,I=[[1,0,0],[0,1,0],[0,0,1]],J=[[-1,0,0],[0,1,0],[0,0,-1]];
const near=(a,b)=>assert(Math.abs(a-b)<2e-7,`${a} != ${b}`),vec=(a,b)=>a.forEach((x,i)=>near(x,b[i]));
const mouths=[{center:[100,0,0],basis:I},{center:[200,0,0],basis:I},{center:[0,0,3.6],basis:J},{center:[0,0,-3.6],basis:I}].map(m=>({...m,velocity:[0,0,0],clock:0}));
const base={id:'clock',type:'clock',chart:0,position:[.3,.1,0],velocity:[0,0,.8],angles:[0,0,0],size:[.1,.1,.1],color:[1,.8,.4],time:0,proper:0};
const lap=(7.2-.6+Math.PI*.12)/.8,proper=lap*.6;
const det=E=>{const a=E[0].slice(1),b=E[1].slice(1),d=E[2].slice(1);return a[0]*(b[1]*d[2]-b[2]*d[1])-a[1]*(b[0]*d[2]-b[2]*d[0])+a[2]*(b[0]*d[1]-b[1]*d[0]);};
for(const handedness of ['flip','preserve'])for(const roll of [0,30,90,-73,450]){
 const angle=roll*Math.PI/180,ms=JSON.parse(JSON.stringify(mouths));ms[2].gluing={twist:73,handedness};ms[3].gluing={twist:-19,handedness};
 ms[3].basis=[[Math.cos(angle),Math.sin(angle),0],[-Math.sin(angle),Math.cos(angle),0],[0,0,1]];
 const g=new c.PortalGeometry({R:2,a:.3,h:.12,mouths:ms}),f=W.makeInitial(base),e=handedness==='preserve'?1:-1;
 assert.equal(g.mouths[2].gluing.twist,0);assert.equal(g.mouths[3].gluing.twist,0);
 const expected=([x,y,z])=>[Math.cos(angle)*e*x-Math.sin(angle)*y,Math.sin(angle)*e*x+Math.cos(angle)*y,z];
 const out=g.advance4({chart:0,q:base.position},0,f.U,proper,f.E);assert(out.ok);vec(out.state.q,expected(base.position));near(Math.sign(det(out.vectors)),e);
 for(let i=0;i<3;i++){near(out.vectors[i][0],f.E[i][0]);vec(out.vectors[i].slice(1),expected(f.E[i].slice(1)));}
 const back=g.advance4(out.state,out.time,out.k.map(x=>-x),proper,out.vectors);assert(back.ok);vec(back.state.q,base.position);near(back.time,0);for(let i=0;i<3;i++)vec(back.vectors[i],f.E[i]);
 // An unspecified pair has zero twist and preserves handedness.
 assert.equal(g.mouths[0].gluing.twist,0);assert.equal(g.mouths[0].gluing.handedness,'preserve');
 const built=W.build(base,g,{properRange:[0,proper+1],maxSegments:128});
 const after=built.segments.find(s=>s.chart===0&&s.O[3]<-1);assert(after);for(let i=0;i<3;i++)vec(after.E[i],out.vectors[i]);
 // Rim entry/exit transforms position, azimuthal direction and full tetrad.
 for(const beta of [-.6,.4]){const p=[(2+.3*Math.cos(beta))*.8,(2+.3*Math.cos(beta))*.6,.3*Math.sin(beta)],hit={i:3,p,face:0,localTime:0};
  const k=[2,.1,-.2,.3],entered=g._enter4(hit,k,f.E),exited=g._exit4(entered.state,0,entered.k,entered.vectors,1);
  vec(exited.state.q,g.worldEvent(3,0,p).q);vec(exited.k,k);for(let j=0;j<3;j++)vec(exited.vectors[j],f.E[j]);
 }
 // General mouth rolls need not repeat orientation after two laps. Repeated
 // material frames must match physical transport at positive/negative epochs.
 const loop={...base,position:[0,0,0],angles:[21,-17,9],loopPair:1},loopFrame=W.makeInitial(loop),r=W.build(loop,g,{maxSegments:128});
 for(const cycles of [-3,1,4,21]){
  const direct=g.advance4({chart:0,q:[0,0,0]},0,loopFrame.U.map(x=>x*Math.sign(cycles)),r.properPeriod*Math.abs(cycles),loopFrame.E);
  assert(direct.ok);const repeated=G.repeatFrame(loopFrame.E,r.segments[0].periodRotation,cycles);
  for(let j=0;j<3;j++)vec(repeated[j],direct.vectors[j]);
 }
}
assert.equal(G.normalize({twist:NaN}).twist,0);assert.throws(()=>G.normalize({handedness:'invalid'}));
vec(G.vector([1,2,3],{twist:90,handedness:'preserve'}),[-1,2,3]);
console.log('PASS: forced-zero legacy twist, mouth roll/parity, inverse transport, finite body frames, curved-rim seam and accumulated loop orientation');
