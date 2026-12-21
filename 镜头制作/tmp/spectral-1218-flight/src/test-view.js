await p.waitForTimeout(850);
console.log(await p.evaluate(()=>[document.getElementById('status').textContent,film.readyState,film.error?.message,active,document.querySelector('aside').scrollHeight]));
const ss=async name=>{if(args.includes('shots'))await p.screenshot({path:name+'.jpg',quality:90})};
await ss('时空图');
// The centre ray at 4.59 s used to break on a moving cap, about 1.4 s
// later along the backwards trace than its crossing of the yellow disk.
await p.evaluate(()=>{setT(4.59);$('links').click()});
await p.waitForFunction(()=>!pending&&!dirty&&bundle.length===13);
const check=await p.evaluate(()=>{
 const [first,second]=bundle[6].paths;
 const q=cam(state.t),a=position(state.t).yaw*Math.PI/180;
 const s=(q[0]+.6*q[2])/(Math.sin(a)+.6/state.c);
 const t=q[2]-s/state.c,y=q[1]+s*Math.cos(a);
 const B=[-.6*t,y,t],A=[0,2*y,2*t*Math.sqrt(1-(.6/state.c)**2)];
 const error=(x,y)=>Math.max(...x.map((v,j)=>Math.abs(v-y[j])));
 if(first[3]!==1||second[4].from!==0||error(first[1],B)>1e-10||error(second[0],A)>1e-10)
  throw Error('Folded disk events do not match the analytical intersection');
 return {B:first[1],A:second[0],D:second[2]};
});
console.log(check);
await p.click('#cuts');
await p.waitForFunction(()=>!pending&&!dirty&&active.endsWith(':cuts'));
await p.evaluate(E=>{
 const r=bundle[6].paths;
 if(r[0][4].kind!==5||r[1][2]!==E)throw Error('Cut comparison changed the physical ray');
 $('links').click();$('cuts').click();
},check.D);
await p.waitForFunction(()=>!pending&&!dirty&&!active.endsWith(':cuts'));
for(const [t,n,c] of [[0,25,1.5],[5,13,299792458],[-9,1,299792458],[1.25,81,1.5],[-4.5,256,299792458],[-1.25,13,1.5]]){
 await p.evaluate(([t,n,c])=>{if(state.c!==c)light(c);setT(t);number(n)},[t,n,c]);
 await p.waitForFunction(()=>!pending&&!next&&bundle.length===state.n,null,{timeout:12000});
 await p.waitForFunction(()=>film.readyState>=2&&!film.seeking&&Math.abs(film.currentTime-state.t-10)<.017,null,{timeout:8000});
 console.log(await p.evaluate(()=>[active,film.currentTime,film.readyState,bundle.filter(r=>r.end!=='延伸').map(r=>r.end).slice(0,4),bundle[state.i].paths.length, $('status').textContent]));
 if(t===0)await ss('共面');
}
await p.click('#play');await p.waitForTimeout(1200);await p.click('#play');await p.waitForTimeout(400);
console.log(await p.evaluate(()=>[active,film.currentTime,film.readyState,state.t]));
await p.setViewportSize({width:1280,height:720});await p.click('#home');await p.evaluate(()=>{number(9);setT(3);$('links').click()});await p.waitForTimeout(500);await ss('切面');

await p.setViewportSize({width:1440,height:900});

await p.evaluate(()=>{light(299792458);number(33);setT(10);$('solo').click();$('fit').click();pick(9)});
await p.waitForFunction(()=>!pending&&bundle.length===33);
await p.waitForTimeout(450);console.log(await p.evaluate(()=>[H,T,$('reticle').style.left,film.currentTime,film.readyState]));await ss('全程');
