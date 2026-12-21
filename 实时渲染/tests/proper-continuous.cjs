const assert=require('assert'),fs=require('fs'),path=require('path'),vm=require('vm'),{c,P}=require('./proper-core.cjs');
for(const name of ['validation','bodies'])vm.runInContext(fs.readFileSync(path.join(__dirname,'../proper-portal/'+name+'.js'),'utf8'),c);
const I=[[1,0,0],[0,1,0],[0,0,1]],mouth=(x)=>({center:[x,0,0],basis:I,velocity:[0,0,0],clock:0}),flip=[{tau:0},{tau:4,omega:[0,.16,0]},{tau:44,omega:[0,.16,0]},{tau:48}],translation=[{tau:0},{tau:3,a:[0,0,.025]},{tau:6},{tau:9,a:[0,0,-.025]},{tau:12},{tau:15,a:[0,0,-.025]},{tau:18},{tau:21,a:[0,0,.025]},{tau:24}],spin=[{tau:0,omega:[0,.16,0]},{tau:2*Math.PI/.16,omega:[0,.16,0]}];
function make(keys,reference=0){const g=new c.PortalGeometry({R:2,a:.3,h:.12,mouths:[mouth(-7),{...mouth(7),motion:{mode:'loop',reference,keys}}]});P.setup(g);return g;}
let maxRoundtrip=0,maxDerivative=0,maxSeam=0;
for(const keys of [flip,translation,spin]){const g=make(keys),tr=g.proper.tracks[1],period=tr.period;assert(P.validate(g).allTimes);assert.equal(tr.loop,true);const rows=tr.samples.length;
 for(const n of [-1000,-2,-1,0,1,3,1000])for(const phase of [0,.1,period*.3,period-.0001]){const t=n*period+phase,y=[.1,.2,.15],X=tr.event(t,y),e=tr.local(X),error=Math.hypot(e.tau-t,...P.sub(e.y,y));maxRoundtrip=Math.max(maxRoundtrip,error);assert(error<2e-8);const s=tr.at(t),h=1e-4,da=P.mul(P.sub(tr.at(t+h).z,tr.at(t-h).z),1/(2*h)),err=P.norm(P.sub(da,s.F[0]));maxDerivative=Math.max(maxDerivative,err);assert(err<3e-7);const cc=tr.controls(t),next=tr.controls(t+period);assert(P.norm(P.sub(cc.a,next.a))+P.norm(P.sub(cc.w,next.w))<1e-10);}
 for(const n of [-1,1,5]){const t=n*period,h=1e-7,A=tr.at(t-h),B=tr.at(t+h),err=Math.max(...A.F.map((v,i)=>P.norm(P.sub(v,B.F[i]))));maxSeam=Math.max(maxSeam,err);assert(err<1e-6);assert(P.norm(P.sub(A.z,B.z))<1e-6);}
 assert.equal(tr.samples.length,rows);assert(tr.controls(period*100+period*.15).a.some(x=>x!==0)||tr.controls(period*100+period*.15).w.some(x=>x!==0));
 // A reference event several cycles away still anchors its own position/frame.
 const anchored=make(keys,period*3+1).proper.tracks[1],s=anchored.at(period*3+1),ref=P.inertial(anchored.m,period*3+1);assert(P.norm(P.sub(s.z,ref.z))<2e-8);assert(Math.max(...s.F.map((v,i)=>P.norm(P.sub(v,ref.F[i]))))<2e-8);
 // Camera / particles can cross either mouth well beyond the original table.
 for(const entering of [0,1]){const t=period*20+6,event=g.worldEvent(entering,t,[.1,.1,g.a+.5]),k=g.worldFour(entering,c.PortalMotion.boost([1,0,0,0],[0,0,-.55]),t),r=g.advance4({chart:0,q:event.q},event.time,k,2.5);assert(r.ok,r.reason);assert.equal(r.state.chart,0);assert(r.transitions>=2);assert(P.norm(g.localEvent(1-entering,r.time,r.state.q).q)<4);}
}
assert.throws(()=>make([{tau:0},{tau:2,a:[.03,0,0]},{tau:4}]),/相同速度/);
assert.throws(()=>make([{tau:0,omega:[0,.1,0]},{tau:4,omega:[0,.2,0]}]),/首尾/);
// An offset rotation axis: simultaneous centripetal acceleration and rotation,
// with a boosted initial frame. Its center follows an actual spatial circle.
{const radius=4,omega=.06,v=radius*omega,gamma=1/Math.sqrt(1-v*v),a=-gamma*gamma*omega*omega*radius,w=gamma*gamma*omega,period=2*Math.PI/(gamma*omega),g=new c.PortalGeometry({R:2,a:.3,h:.12,mouths:[mouth(-14),{...mouth(14),velocity:[0,0,-v],motion:{mode:'loop',keys:[{tau:0,a:[a,0,0],omega:[0,w,0]},{tau:period,a:[a,0,0],omega:[0,w,0]}]}}]});P.setup(g);assert(P.validate(g).allTimes);const tr=g.proper.tracks[1];assert(!tr.linearCenter&&!tr.spinAxis);for(const n of [-3,0,4])for(const f of [0,.13,.37,.81]){const t=(n+f)*period,s=tr.at(t),angle=gamma*omega*t;assert(P.norm(P.sub(s.z,[gamma*t,10+radius*Math.cos(angle),0,-radius*Math.sin(angle)]))<2e-7);const X=tr.event(t,[.2,.1,.15]),back=tr.local(X);assert(Math.hypot(back.tau-t,...P.sub(back.y,[.2,.1,.15]))<1e-8);}console.log('PASS off-center rotating portal against analytic circular worldline');}
// A periodic door's tube is checked for all times, not just its first period.
const clash=make(translation);clash.mouths[0].velocity=[.1,0,0];clash.proper=null;assert.throws(()=>P.validate(clash),/包络可能相交/);
console.log('PASS unlimited positive/negative cycles, physical clocks, frame continuity, reference anchoring, camera crossings and all-time separation',{maxRoundtrip,maxDerivative,maxSeam});
