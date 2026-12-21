const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8');
const scripts=[...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).map(m=>m[2]);
const c=vm.createContext({console,Blob,TextEncoder});for(const code of scripts.slice(0,-1))vm.runInContext(code,c);
const I=[[1,0,0],[0,1,0],[0,0,1]],J=[[-1,0,0],[0,1,0],[0,0,-1]],near=(a,b)=>assert(Math.abs(a-b)<1e-7,`${a} != ${b}`);
const mouths=[{center:[100,0,0],basis:I},{center:[200,0,0],basis:I},{center:[0,0,3.6],basis:J},{center:[0,0,-3.6],basis:I}].map(m=>({...m,velocity:[0,0,0],clock:0}));
const g=new c.PortalGeometry({R:2,a:.3,h:.12,mouths}),W=c.ClockWorldlines;
assert(c.PortalCollision.validate(mouths,2,.3).ok);
assert.throws(()=>c.PortalCollision.validate([...mouths,{...mouths[2]},{...mouths[3]}],2,.3));
const object={id:'loop',type:'clock',chart:0,position:[0,0,0],velocity:[0,0,.8],angles:[0,0,0],size:[.44,.44,.44],color:[1,.8,.4],time:0,proper:0,loopPair:1};
const result=W.build(object,g,{maxSegments:128});near(result.period,2*(7.2-.6+Math.PI*.12)/.8);near(result.properPeriod,result.period*.6);
assert(result.segments.some(s=>s.chart>0&&s.pair===1));assert(result.segments.length<20);
const f=W.makeInitial(object);let state={chart:0,q:[0,0,0]},time=0,U=f.U,E=f.E,crossings=0;
for(let i=0;i<1000;i++){
 const r=g.advance4(state,time,U,result.properPeriod/100,E);assert(r.ok,r.reason);state=r.state;time=r.time;U=r.k;E=r.vectors;crossings+=r.transitions;
 if(state.chart>0)assert.equal(state.pair,1);near(U[0],5/3);
}
near(time,result.period*10);near(state.q[2],0);assert(crossings>=40);
const raw=g.advance({chart:0,q:[0,0,0]},[0,0,1],4);assert(raw.ok);assert(raw.state.chart===0&&raw.state.q[2]<0);
function hit(t){let best=null;for(const s of result.segments.filter(s=>s.chart===0)){const h=W.intersect(s,[t,3,0,0],[0,-1,0,0]);if(h&&(!best||h.lambda<best.lambda))best=h;}assert(best,'Periodic clock absent');return best;}
const first=hit(0);for(const n of [-1000,-1,1,1000,100000]){const h=hit(n*result.period);near(h.lambda,first.lambda);near(h.proper-first.proper,n*result.properPeriod);}
// No accidental pairing with A/B; ordinary trajectories and accelerated bodies
// preserve throat identity as well as the deliberately periodic default clock.
const ordinary={...object};delete ordinary.loopPair;
const finite=W.build(ordinary,g,{properRange:[0,5],maxSegments:128});assert(finite.segments.some(s=>s.pair===1&&s.chart>0));
const movingOther=mouths.map(m=>({...m}));movingOther[0].velocity=[0,.1,0];
assert(W.build(object,new c.PortalGeometry({R:2,a:.3,h:.12,mouths:movingOther})).period>0);
console.log('PASS: multiple pair collision checks, CPU camera pairing, finite worldlines, 10 complete cycles, periodic clock intersections/readings through 100000 periods, moving unrelated mouth');
