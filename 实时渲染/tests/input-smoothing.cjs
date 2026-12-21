const assert=require('assert'),{Smoother}=require('../studio/input.js');
const near=(a,b)=>assert(Math.abs(a-b)<1e-10,`${a} != ${b}`),tau=.2;
const s=new Smoother();let result=s.step(tau,[1,0,0,1],tau,tau);
near(s.keys[0],1-Math.exp(-1));near(result.thrust[0],Math.exp(-1));
result=s.step(tau,[0,0,0,0],tau,tau);near(s.keys[0],(1-Math.exp(-1))*Math.exp(-1));
function run(fps){const s=new Smoother();let distance=0,mouse=0;s.pushMouse(.5,-.25);
 for(let i=0;i<fps*2;i++){const r=s.step(1/fps,[i<fps?1:0,0,0,0],tau,tau);distance+=r.thrust[0]/fps;mouse+=r.mouse[0];}
 return {distance,mouse,tail:s.mouse[0]};}
const a=run(30),b=run(144);near(a.distance,b.distance);near(a.mouse,b.mouse);near(a.mouse+a.tail,.5);
s.reset();s.pushMouse(1,-1);result=s.step(.01,[1,-1,0,1],0,0);assert.deepStrictEqual(result,{thrust:[1,-1,0],roll:1,mouse:[1,-1]});
assert.deepStrictEqual(s.step(.01,[0,0,0,0],0,0),{thrust:[0,0,0],roll:0,mouse:[0,0]});
s.pushMouse(2,3);s.reset();assert.deepStrictEqual(s.keys,[0,0,0,0]);assert.deepStrictEqual(s.mouse,[0,0]);
console.log('PASS: exponential press/release, exact frame-average, 30/144 fps consistency, conserved mouse motion, zero and reset');
