// Exercise the actual button, Space handler and frame loop without GPU rendering.
const assert=require('assert'),{c,D,base,el,handlers}=require('./units-elastic.cjs');
const plain=JSON.parse(JSON.stringify(base));plain.objects=[];
plain.mouths=[-20,20].map(x=>({center:[x,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0],clock:0}));
function moving(C,w=1){
 c.testUnsetLock();D.setScene(plain);D.setLightSpeed(C,false);
 const eta=w/C;
 D.setCamera({state:{chart:0,q:[0,0,8]},mode:'free',coordinateTime:0,properTime:0,
  U:[Math.cosh(eta),0,0,Math.sinh(eta)],E:[[0,1,0,0],[0,0,1,0],[Math.sinh(eta),0,0,Math.cosh(eta)]]});
 D.setSettings({timeScale:1,brakeDuration:1});D.setPaused(false);
}
const near=(a,b,tol=2e-10)=>assert(Math.abs(a-b)<=tol,`${a} != ${b}`);
const w=C=>Math.asinh(Math.hypot(...D.camera.U.slice(1)))*C;
for(const C of [1,1000,299792458,1e12])for(const startW of [1,.001]){
 moving(C,startW);el('smoothBrake').onclick();assert(c.hostEval('!!braking'),`brake starts at c=${C}`);
 for(let i=0;i<20;i++){
  c.hostEval('advanceSceneTime(.05,{})');
  const x=(i+1)/20;near(w(C)/startW,1-x*x*(3-2*x),2e-9);
 }
 assert(!c.hostEval('braking'));near(w(C),0);near(D.camera.properTime/C,1);
}
// Keep the real input/time integration; stub only presentation and GPU work.
c.hostEval('draw=()=>{};drawInsetCamera=()=>{};studio.live=()=>{};ready=false;stopped=false;');
const key=code=>{for(const fn of handlers.get('keydown')||[])fn({code,repeat:false,target:{tagName:'CANVAS'},preventDefault(){}});};
function snapshot(){return JSON.stringify({state:D.camera.state,U:D.camera.U,E:D.camera.E,T:D.camera.coordinateTime,P:D.camera.properTime});}
for(const C of [1,299792458])for(const elastic of [false,true]){
 moving(C);if(elastic)c.testSetLock();
 assert(!('time' in D.elastic));assert(!('playing' in D.elastic));
 D.setSettings({timeScale:2});c.hostEval('tick(1000);tick(1050)');near(D.camera.properTime/C,.1);
 near(D.camera.coordinateTime/C,.1*Math.cosh(1/C));
 key('Space');assert(D.getState().render.paused);const saved=snapshot();
 key('KeyW');c.hostEval('tick(1100);tick(1150)');assert.equal(snapshot(),saved,'Space freezes both camera and scene event');
 key('Space');c.hostEval('tick(1200);tick(1250)');near(D.camera.properTime/C,.2);
 assert.notEqual(snapshot(),saved);
 // A pause must also preserve, rather than cancel, an in-progress smooth stop.
 D.setSettings({timeScale:1});el('smoothBrake').onclick();c.hostEval('tick(1300)');
 const elapsed=c.hostEval('braking.elapsed'),before=snapshot();assert(elapsed>0);
 key('Space');c.hostEval('tick(1350);tick(1400)');near(c.hostEval('braking.elapsed'),elapsed);assert.equal(snapshot(),before);
 key('Space');c.hostEval('tick(1450);tick(1500)');assert(c.hostEval('braking.elapsed')>elapsed);
 c.testUnsetLock();
}
// The storyboard's authored seconds and m/s² must agree with interactive flight.
for(const C of [1,299792458]){
 moving(C,.3);const initial=c.PortalStudioCore.snapshot(D.camera);
 const physical=c.PortalStudioCore.cameraTrack(initial,{mode:'physical',controls:[{t:0,acceleration:[.2,0,0]}]},D.geometry,.1).end();
 D.camera.acceleration=.2;for(let i=0;i<12;i++)D.camera.update(1/120,{thrust:[1,0,0]});
 near(physical.coordinateTime/C,D.camera.coordinateTime/C);near(physical.properTime/C,.1);
 physical.state.q.forEach((v,j)=>near(v,D.camera.state.q[j]));
 const path=[{t:0,position:[0,0,8],ease:'linear'},{t:2,position:[.4,0,8]}];
 const tracked=c.PortalStudioCore.cameraTrack(initial,{mode:'physical',path},D.geometry,2).sample(1);
 near(tracked.coordinateTime/C,1);near(tracked.properTime/C,Math.sqrt(1-(.2/C)**2));
 near(tracked.U[1]/tracked.U[0]*C,.2);near(tracked.state.q[0],.2);
}
console.log('PASS smooth braking at c=1/1000/SI/1e12, including 1 mm/s; shared Space pause, time scale and camera clocks with/without elastic data; brake pause/resume');
