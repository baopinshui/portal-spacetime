const assert=require('assert');
await p.locator('#wReplay').click();
let first=await ev(()=>weyl.state());await wait(1100);
let second=await ev(()=>weyl.state());console.log('dz/dt =',(second.smallZ-first.smallZ)/(second.labSeconds-first.labSeconds));
await p.locator('[data-time-scale="4"]').count().then(async count=>{if(count)await p.locator('[data-time-scale="4"]').click();else await ev(()=>{let e=document.getElementById('timeScale');e.value=4;e.dispatchEvent(new Event('change'))})});
const seq=await ev(async()=>{
 const d=portalDebug,samples=[];let last=weyl.state().labSeconds,n=0,err=0,delta=0,failures=0,start=performance.now();
 while(performance.now()-start<14000){
  await new Promise(requestAnimationFrame);
  const a=weyl.state(),t=a.labSeconds;
  if(t<last||!Number.isFinite(t))failures++;
  if(n++%160===0)samples.push([t.toFixed(3),a.smallZ.toFixed(4)]);
  delta=Math.max(delta,t-last);err=Math.max(err,Math.abs(a.smallZ-.1*t));last=t;
  if(t>=24)break;
 }
 return {last,delta,n,failures,err,samples,gl:d.gl.getError(),stage:d.getState().render.stage};
});console.log(seq);assert(seq.last===24&&!seq.failures&&!seq.gl);
await save('end');await p.locator('#wReplay').click();await wait(250);
assert(await ev(()=>weyl.state().labSeconds< -15));
await p.locator('#wZero').click();await p.locator('#raySpace').click();await wait(1300);await save('spaceFinal',true);
await p.locator('#rayNull').click();await wait(1200);
await p.locator('#lightSI').click();await ev(()=>weyl.seek(21));await save('dayFinal',true);
await p.locator('#lightOne').click();await p.locator('[data-wview="4"]').click();await save('pocketFinal',true);
console.log(await ev(()=>[portalDebug.getState().camera.chartScale,portalDebug.gl.getError(),portalDebug.getState().render.stage]));
