const assert=require('assert'),fs=require('fs'),path=require('path'),vm=require('vm');
const {c,P}=require('./proper-core.cjs');
vm.runInContext(fs.readFileSync(path.join(__dirname,'../proper-portal/units.js'),'utf8'),c);
const I=[[1,0,0],[0,1,0],[0,0,1]],reports=[];
function track(A,period=24,C=1,extra={}){return new P.Track({center:[0,0,0],velocity:[0,0,0],basis:I,clock:0,unitC:C,motion:{mode:'loop',reference:0,harmonic:{tau:0,amplitude:A,period}},...extra},2.3,{R:2,a:.01});}
for(const C of [1,10,299792458])for(const beta of C===1?[.095,.5,.8]:[.095]){
 const period=24*C,A=beta*24/(2*Math.PI),tr=track(A,period,C),omega=2*Math.PI/period;
 let position=0,velocity=0,acceleration=0,jerk=0;
 for(let j=0;j<=2000;j++){
  const tau=tr.period*(j/1000-.5),s=tr.at(tau),T=s.z[0],angle=omega*T,v=A*omega*Math.sin(angle),g=1/Math.sqrt(1-v*v),a=A*omega*omega*Math.cos(angle),ad=-omega*omega*v;
  position=Math.max(position,Math.abs(s.z[3]-A*(1-Math.cos(angle))));velocity=Math.max(velocity,Math.abs(s.F[0][3]/s.F[0][0]-v));acceleration=Math.max(acceleration,Math.abs(s.a[2]-g**3*a)*C*C);jerk=Math.max(jerk,Math.abs(s.ad[2]-(g**4*ad+3*g**6*v*a*a))*C**3);
  assert(Math.abs(P.md(s.F[0],s.F[0])+1)<1e-12);
 }
 assert(position<2e-8,JSON.stringify({beta,C,position}));assert(velocity<2e-8);assert(acceleration<2e-8);assert(jerk<2e-6,JSON.stringify({beta,C,jerk}));
 assert(Math.hypot(...tr.cycleDelta.slice(1))<1e-10);assert(Math.abs(tr.cycleDelta[0]-period)<1e-9*C);assert(tr.period<period);
 const left=tr.at(-1e-7*C),right=tr.at(1e-7*C);assert(P.norm(P.sub(left.a,right.a))*C*C<1e-7);assert(P.norm(P.sub(left.F[0],right.F[0]))<1e-6);
 reports.push({C,beta,samples:tr.samples.length,position,velocity,acceleration,jerk});
}
// Preserve an edited event at an arbitrary phase and a nonzero starting boost.
const base=track(.36),reference=base.period*.37,m={center:[7,2,-4],basis:I,velocity:[.2,.1,-.15],clock:2,motion:{mode:'loop',reference,harmonic:{tau:0,amplitude:.36,period:24}}},anchored=new P.Track(m,2.3,{R:2,a:.01}),want=P.inertial(m,reference),got=anchored.at(reference);
assert(P.norm(P.sub(want.z,got.z))<1e-10);for(let j=0;j<4;j++)assert(P.norm(P.sub(want.F[j],got.F[j]))<1e-10);
const scaled=c.PortalUnits.motion(m.motion,10);assert(scaled.harmonic.amplitude===.36&&scaled.harmonic.period===240&&scaled.reference===reference*10);
assert.throws(()=>track(5),/最大速度/);assert.throws(()=>track(1,24,1,{motion:{mode:'once',harmonic:{tau:0,amplitude:1,period:24}}}),/无限循环/);
assert.throws(()=>new P.Track({center:[0,0,0],basis:I,motion:{mode:'loop',harmonic:{tau:0,amplitude:.1,period:1}}},10,{R:2,a:10}),/1\+a·y/);
fs.writeFileSync(path.join(__dirname,'artifacts/harmonic-preset-physics.json'),JSON.stringify(reports,null,2));
console.log('PASS harmonic coordinate-time trajectory, proper acceleration/jerk, cycle, reference event, units and physical limits',reports);
