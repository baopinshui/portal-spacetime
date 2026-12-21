const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(path.join(__dirname,'..','portal_realtime_v3_3.html'),'utf8');
const scripts=[...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).map(m=>m[2]);
const ctx=vm.createContext({console,Blob,TextEncoder});for(const code of scripts.slice(0,-1))vm.runInContext(code,ctx);
const C=ctx.PortalStudioCore,W=ctx.ClockWorldlines;
const I=[[1,0,0],[0,1,0],[0,0,1]],g=new ctx.PortalGeometry({R:2,a:.16,h:1.2,mouths:[{center:[0,0,10],basis:I,velocity:[0,0,-.2],clock:0},{center:[100,100,100],basis:I,velocity:[0,0,0],clock:0}]});
const object={id:'body',name:'body',type:'box',chart:0,position:[0,0,0],velocity:[0,0,0],angles:[0,0,0],size:[.1,.1,.1],time:0,proper:0,color:[1,0,0]};
const diagram={keys:[{t:0,expand:0},{t:2,expand:0},{t:3,expand:1},{t:5,expand:1},{t:6,expand:0},{t:8,expand:0}]};
assert.equal(C.mainTime(1,diagram),1);assert.equal(C.mainTime(4,diagram),2);assert.equal(C.mainTime(7,diagram),3);assert.equal(C.mainTime(6,diagram),2);
assert.equal(C.mainTime(7,diagram,2),6);assert.equal(C.mainTime(4,diagram,.25),.5);assert.equal(C.mainTime(7,diagram,0),0);
for(const rate of [-1,101,NaN,Infinity,'2',null])assert.throws(()=>C.timeScale(rate),/时间倍率/);
assert.throws(()=>C.normalizeDocument({scene:{settings:{timeScale:-1}},shots:[{duration:1}]},{}),/时间倍率/);
assert.throws(()=>C.normalizeDocument({shots:[{duration:1,timeScale:-1}]},{}),/时间倍率/);
assert.equal(C.normalizeDocument({shots:[{duration:5,timeScale:2},{duration:3,timeScale:0}]},{}).duration,8);
assert.throws(()=>C.normalizeDocument({shots:[{duration:2,rayModeKeys:[{t:1,value:1}]}]},{}),/t=0/);
assert.throws(()=>C.normalizeDocument({shots:[{duration:2,rayModeKeys:[{t:0,value:2}]}]},{}),/0–1/);
assert.throws(()=>C.normalizeDocument({shots:[{duration:2,rayModeKeys:[{t:0,value:0,ease:'hold'},{t:1,value:1}]}]},{}),/连续/);
for(let i=0;i<=100;i++){const p=i/100,r=C.rayVisual(p);assert(r.blend>=0&&r.blend<=1);assert(r.radiometry>=0&&r.radiometry<=1);assert.equal(r.blend,p);assert.equal(r.radiometry,1-p);if(i)assert(r.blend>=C.rayVisual((i-1)/100).blend);}
assert.equal(C.rayVisual(0).blend,0);assert.equal(C.rayVisual(1).blend,1);assert.equal(C.rayVisual(0).radiometry,1);
const curve=[{t:0,position:[0,0,0]},{t:10,position:[1,0,0]}];assert.deepEqual([...C.path(curve,0).velocity],[0,0,0]);assert(C.norm(C.path(curve,9.999).velocity)<1e-6);assert(Math.abs(C.path(curve,5).position[0]-.5)<1e-12);
assert.throws(()=>C.checkPath([{t:0,position:[0,0,0]},{t:1,position:[2,0,0]}],true,'test'),/光速/);
assert.throws(()=>C.normalizeDocument({shots:[{duration:1,kind:'physics',sceneKeys:[{t:0}]}]},{}),/transition/);
const finite=W.build(object,g,{properRange:[0,1]});assert.equal(finite.events.length,0);assert.equal(finite.segments[0].properMax,1);assert.equal(finite.segments[0].clipPlanes.length,0);
const pathMotion=C.buildMotion({...object,motion:{step:.1,path:curve}},g);assert(pathMotion.segments.length>=102);assert(pathMotion.segments.every(s=>s.properMax>=s.properMin));
// A later encounter outside a bounded acceleration segment must not cause a
// spurious collision or exempt a real finite-volume collision within it.
const forced=C.buildMotion({...object,motion:{duration:2,step:.05,controls:[{t:0,acceleration:[0,0,0]},{t:1,acceleration:[.1,0,0]},{t:2,acceleration:[0,0,0]}]}},g);
assert(forced.segments.some(s=>s.U[1]>.01));
const cam=new ctx.PortalCamera(g,{chart:0,q:[5,0,0]});cam.coordinateTime=0;
const track=C.cameraTrack(C.snapshot(cam),{mode:'physical',controls:[{t:0,acceleration:[.1,0,0]},{t:2,acceleration:[.1,0,0]}]},g,2);
const before=JSON.stringify(track.sample(1.234));track.sample(.3);track.sample(1.9);assert.equal(JSON.stringify(track.sample(1.234)),before);
assert(Math.abs(track.sample(2).U[0]-Math.cosh(.2))<1e-8);assert(Math.abs(track.sample(2).properTime-2)<1e-8);
assert(Math.abs(track.sample(2).coordinateTime-Math.sinh(.2)/.1)<2e-6);
// A rate changes which event is sampled, never the four-velocity at that event.
const accelerated=C.cameraTrack(C.snapshot(cam),{mode:'physical',controls:[{t:0,acceleration:[.1,0,0]}]},g,C.mainTime(1,null,2));
assert.equal(JSON.stringify(accelerated.end()),JSON.stringify(track.sample(2)));
const stoppedTrack=C.cameraTrack(C.snapshot(cam),{mode:'physical',controls:[{t:0,acceleration:[.1,0,0]}]},g,C.mainTime(1,null,0));
assert.equal(stoppedTrack.end().coordinateTime,cam.coordinateTime);
const through=C.buildMotion({...object,time:45,motion:{duration:20,step:.5,controls:[{t:0,acceleration:[0,0,0]},{t:20,acceleration:[0,0,0]}]}},g);
assert(through.segments.some(s=>s.chart===2));assert(through.segments.some(s=>s.chart===0&&Math.abs(s.U[3])>.1));
const properTrack=C.cameraTrack(C.snapshot(cam),{mode:'physical',chart:0,path:[{t:0,position:[5,0,0],ease:'linear'},{t:2,position:[6,0,0]}]},g,2);
assert(Math.abs(properTrack.sample(2).properTime-Math.sqrt(3))<1e-6);
// Manual free flight uses the same proper-time clock as physical controls.
const manual=new ctx.PortalCamera(g,{chart:0,q:[5,0,0]});manual.mode='free';manual.acceleration=.7;
const scripted=C.cameraTrack(C.snapshot(manual),{mode:'physical',controls:[{t:0,acceleration:[.7,0,0]}]},g,2).end();
for(let i=0;i<240;i++)manual.update(1/120,{thrust:[1,0,0]});
assert(Math.abs(manual.properTime-2)<1e-10);assert(Math.abs(manual.U[0]-Math.cosh(1.4))<1e-9);
assert(Math.abs(manual.coordinateTime-Math.sinh(1.4)/.7)<5e-6);
assert(Math.abs(manual.coordinateTime-scripted.coordinateTime)<1e-10);
const timeBefore=manual.coordinateTime,gammaBefore=manual.U[0];
for(let i=0;i<120;i++)manual.update(1/120);
assert(Math.abs(manual.properTime-3)<1e-10);assert(Math.abs(manual.coordinateTime-timeBefore-gammaBefore)<1e-9);
const crossing=new ctx.PortalCamera(g,{chart:0,q:[0,0,14]});crossing.mode='free';crossing._boost([0,0,1],Math.atanh(.6));
const direct=g.advance4(crossing.state,0,crossing.U,12,crossing.E);
for(let i=0;i<1440;i++)crossing.update(1/120);
assert(direct.ok&&!crossing.frozen);assert(crossing.transitions>0);assert(Math.abs(crossing.properTime-12)<1e-9);
assert.equal(crossing.state.chart,direct.state.chart);assert(C.norm(C.sub(crossing.state.q,direct.state.q))<1e-7);assert(Math.abs(crossing.coordinateTime-direct.time)<1e-7);
console.log('PASS: easing, speed validation, freeze timing, bounded histories, accelerated histories, deterministic physical camera');
console.log('PASS: manual proper-time acceleration, agreement with JSON controls, inertial coasting and moving-mouth crossing');
