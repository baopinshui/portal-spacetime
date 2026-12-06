const assert = require('node:assert/strict');
const {c,P} = require('./proper-runtime.cjs')();
const basis=[[1,0,0],[0,1,0],[0,0,1]];
const motion=omega=>({mode:'loop',keys:[{tau:0,omega},{tau:1,omega}]});
function geometry(a,first,second={}){
  const mouths=[{basis,center:[0,0,0],...first},{basis,center:[0,20,0],...second}];
  const g=new c.PortalGeometry({R:2,a,h:2*a/Math.PI,mouths});P.setup(g);return g;
}
const near=(a,b,tol)=>assert(Math.abs(a-b)<tol,`${a} vs ${b}`);
// Common unfolded rotation is flat. Rotate the inertial straight line
// into the face chart and compare on both sides of its light surface.
let worst=0;
for(const rate of [1-1e-9,1,1+1e-9,4,12]){
  const g=geometry(.001,{motion:motion([0,0,rate])},{motion:motion([0,0,-rate])});
  for(const k of [[1,0,0,0],[1,1,0,0],[1,0,0,-1]]){
    const dt=.00004, angle=rate*dt, r=g.advance4({chart:1,pair:0,q:[0,1,0]},0,k,dt);
    assert(r.ok,r.reason);assert.equal(r.state.chart,1);
    const co=Math.cos(angle),si=Math.sin(angle),x=k[1]*dt,y=1+k[2]*dt;
    const want=[co*x+si*y,-si*x+co*y,k[3]*dt];
    worst=Math.max(worst,P.norm(P.sub(r.state.q,want)),Math.abs(r.time-dt),
      Math.abs(P.md(r.k,r.k)-P.md(k,k)));
  }
}
assert(worst<1e-9,`flat-face error ${worst}`);
for(const rate of [.1,.25,.4]){
  const a=.3,g=geometry(a,{motion:motion([rate,0,0])}),k=[1,0,0,0];
  const hit=g.intersectMouth4(0,[0,1,a],-.01,k,.02);assert(hit);
  near(hit.localTime,0,1e-8);
  const r=g.advance4({chart:0,q:[0,1,a]},-.01,k,.05);
  assert(r.ok,r.reason);assert.equal(r.transitions,1);
  near(r.time,.04,2e-8);near(r.state.q[1]**2+r.state.q[2]**2,1+a*a,2e-8);
  near(P.norm(P.sub(r.k,k)),0,2e-7);
}
// A stationary disk in its normal direction still has exact thin scattering.
assert(geometry(0,{motion:motion([0,0,12])}).proper.active);
assert.throws(()=>geometry(0,{motion:motion([.5,0,0])}),/零厚度.*光速/);
assert(geometry(.3,{motion:motion([2,0,0])}).proper.active);
// A coasting observer entering the static B face of a continuously flipping pair.
// A coordinate-time integration of the normalized trajectory gives Δτ ≈ 2.5241575.
const flipping=geometry(.3,{motion:motion([0,1.16,0]),gluing:{twist:0,handedness:'preserve'}});
const entry={chart:2,pair:0,q:[1.320318029138375,-.08730320156873515,.3]};
const U=[1.0017623197043102,.014991725517570016,-.001724954713875669,-.0574457820610159];
const end=flipping.advance4(entry,0,U,3,[],true);
assert.equal(end.termination,'future-incomplete');assert.equal(end.ok,false);
assert.match(end.reason,/未来不完备/);assert.equal(end.state.chart,3);
assert([...end.state.q,...end.k,end.time].every(Number.isFinite));
near(end.travelled,2.5241575,1e-5);
const beforeEnd=flipping.advance4(entry,0,U,2.5,[],true);
assert(beforeEnd.ok,beforeEnd.reason);
// High energy alone cannot end the flight. An axial trajectory crosses a
// stationary rotating throat and exits into the exterior at high finite boost.
const rolling=geometry(.3,{motion:motion([0,0,4])});
const momentum=1e8,fastU=[Math.hypot(1,momentum),0,0,momentum];
const through=rolling.advance4({chart:1,pair:0,q:[0,0,0]},0,fastU,.7/momentum,[],true);
assert(through.ok,through.reason);assert.equal(through.state.chart,0);
assert.equal(through.termination,undefined);
const gradual=geometry(.3,{motion:{keys:[{tau:0},{tau:1,omega:[0,1.16,0]},{tau:100,omega:[0,1.16,0]},{tau:101}]}});
assert.equal(gradual.proper.stationary[0],false);
assert(geometry(0,{motion:motion([.2,0,12])}).proper.active);
assert(geometry(.3,{motion:{keys:[{tau:0},{tau:1,omega:[0,0,12]},{tau:2,omega:[.1,0,0]},{tau:3}]}}).proper.active);
assert.throws(()=>geometry(.3,{motion:{keys:[{tau:0},{tau:1,a:[.5,0,0],omega:[0,0,4]},{tau:2}]}}),/1\+a·y/);
const g=geometry(.3,{velocity:[.8,0,0],motion:motion([0,0,4])});
let sliceError=0;
for(let i=0;i<100;i++){
  const T=i*.21,label=[1.5,0,.1],point=g.worldPoint(0,label,T);
  sliceError=Math.max(sliceError,P.norm(P.sub(g.localEvent(0,T,point).q,label)));
}
assert(sliceError<2e-10,`lab slice error ${sliceError}`);
const longMotion={mode:'loop',reference:3,keys:[{tau:0,omega:[0,0,50]},{tau:40,omega:[0,0,50]}]};
const fast=geometry(.3,{motion:longMotion}).proper.tracks[0];
assert.equal(fast.m.motion.keys[1].tau,40);assert(fast.samples.length<600);
for(const t of [-5,3,5,48]){
  const point=fast.event(t,[1,0,0]),angle=50*(t-3);
  near(point[1],Math.cos(angle),1e-10);near(point[2],Math.sin(angle),1e-10);
}
console.log('PASS fast rotation, swept particle, light surface, boosted lab slices',{worst,sliceError});
