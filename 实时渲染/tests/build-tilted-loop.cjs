const fs=require('fs'),vm=require('vm'),path=require('path'),assert=require('assert');
const h=fs.readFileSync('portal_realtime_v3_3.html','utf8'),c=vm.createContext({console,Blob,TextEncoder});
for(const m of [...h.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
const saved=JSON.parse(fs.readFileSync(process.argv[2]||'C:/Users/bcy00/Downloads/portal_scene (1).json','utf8'));
const angle=2*Math.PI/180,cs=Math.cos(angle),sn=Math.sin(angle);saved.mouths[3].basis=saved.mouths[3].basis.map(([x,y,z])=>[cs*x+sn*z,y,-sn*x+cs*z]);
const g=new c.PortalGeometry({...saved.params,mouths:saved.mouths}),clock=saved.objects.find(o=>o.loopPair===1);delete clock.loopPair;
Object.assign(clock,{name:'2° 非平行门 · 受控时钟',time:0,proper:0,position:[0,0,0],velocity:[0,0,0]});
const f=c.ClockWorldlines.makeInitial(clock),actor=new c.PortalCamera(g,{chart:0,q:[0,0,0]});actor.U=f.U;actor.E=f.E;actor.mode='free';
const mdot=(a,b)=>-a[0]*b[0]+a.slice(1).reduce((s,x,i)=>s+x*b[i+1],0),norm=a=>Math.hypot(...a),step=.25,keys=[],samples=[];
let brake=null;
for(let i=0;i<160;i++){
 const t=i*step,q=actor.state.q,chart=actor.state.chart;
 if(!brake&&t>=25&&chart===0&&q[2]>=-.8&&q[2]<0)brake={t,eta:Math.acosh(actor.U[0]),direction:actor.U.slice(1).map(x=>x/norm(actor.U.slice(1)))};
 let a=[0,0,0];
 if(brake){const u=Math.min(1,(t+step-brake.t)/1.5),eta=brake.eta*(1-3*u*u+2*u*u*u),target=[Math.cosh(eta),...brake.direction.map(x=>x*Math.sinh(eta))];a=actor.E.map(e=>mdot(e,target));const len=norm(a),change=Math.asinh(len);a=a.map(x=>len?x/len*change/step:0);}
 else if(chart===0&&Math.abs(q[2])<1.8){
  const x=Math.max(-.24,Math.min(.24,-.7*q[0])),y=Math.max(-.24,Math.min(.24,-.7*q[1])),v=[x,y,Math.sqrt(.64-x*x-y*y)],target=[5/3,...v.map(x=>x*5/3)];
  a=actor.E.map(e=>mdot(e,target));const len=norm(a),change=Math.asinh(len);a=a.map(x=>len?x/len*change/Math.max(.5,step):0);
 }
 keys.push({t:t+step/2,acceleration:a});const size=norm(a),axis=a.map(x=>size?x/size:0);
 if(size)actor._boost(axis,size*step/2);const moved=actor._drift(step);actor.properTime+=moved;if(actor.frozen)throw Error(actor.lastError);if(size)actor._boost(axis,size*step/2);
 samples.push({proper:actor.properTime,time:actor.coordinateTime,chart:actor.state.chart,q:[...actor.state.q],speed:actor.beta,transitions:actor.transitions});
 if(brake&&t+step>=brake.t+1.5)break;
}
if(!brake)throw Error('Failed to finish controlled sequence');
const duration=samples.length*step;clock.motion={duration,step,controls:[{t:0,acceleration:keys[0].acceleration},...keys,{t:duration,acceleration:keys.at(-1).acceleration}]};
console.log('PATH',JSON.stringify({duration,end:samples.at(-1),crossings:actor.transitions,maxX:Math.max(...samples.filter(s=>s.chart===0).map(s=>Math.abs(s.q[0])))}));
const actualAngle=Math.acos(-g.mouths[2].basis[2].reduce((sum,x,i)=>sum+x*g.mouths[3].basis[2][i],0))*180/Math.PI;
assert(Math.abs(actualAngle-2)<1e-9,'Normals must differ from antiparallel by 2 degrees');
assert(actor.transitions>=10,'Need at least five complete portal passages');assert(actor.beta<1e-10,'Final inertial tail must rest safely');
assert(samples.every(s=>s.chart<=2),'Clock must stay out of curved rim');
const built=c.PortalStudioCore.buildMotion(clock,g);console.log('BUILT',built.segments.length,built.events.length);
saved.camera={mode:'static',state:{chart:0,q:[.9,.5,0]},forward:[0,0,1],up:[0,1,0],coordinateTime:20,properTime:20};saved.settings.fov=70;saved.settings.timeScale=1;
fs.writeFileSync('tests/fixtures/loop-tilted-2deg.json',JSON.stringify(saved,null,2));fs.writeFileSync('tests/fixtures/loop-tilted-2deg-trajectory.json',JSON.stringify({normalDeviationDegrees:2,step,duration,samples},null,2));
