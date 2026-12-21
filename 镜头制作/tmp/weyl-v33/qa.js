const assert=require('assert');
const res=await ev(()=>{
 const d=portalDebug,g=d.gl;
 const st=()=>weyl.state();
 const tests=[];
 function check(name,ok){if(!ok)throw Error(name);tests.push(name)}
 let w=st();check('startup',w.labSeconds<0&&Math.abs(w.smallZ-.1*w.labSeconds)<1e-9&&w.R.join()==='2,1');
 weyl.seek(0);check('seek',st().smallZ===0);
 const T=0,b=.1,y=1/Math.sqrt(1-b*b),S0={chart:0,q:[1.65,0,1.]};
 const tr=weyl.trace(S0,T,[-1,1,0,0],.6);
 check('wall',Math.abs(tr.S-.5)<1e-12&&Math.abs(tr.state.q[0]-1.125)<1e-9&&Math.abs(tr.time-y*(-.6+b)/2)<1e-10);
 const rev=weyl.trace(tr.state,tr.time,tr.k.map(x=>-x),.6,[],tr.S);
 check('reverse',rev.S===1&&Math.abs(rev.time)<1e-12&&Math.hypot(...rev.state.q.map((x,i)=>x-S0.q[i]))<1e-11);
 let errQ=0,errK=0,N=0,maxN=0,energy=0;
 for(let j=0;j<160;j++){
  let a=.037*j,z=.12*Math.sin(a),x=2.17,y=.07*Math.sin(j*3),k=[-1,-Math.cos(a),Math.sin(a),0];
  const state={chart:0,q:[x,y,z]},t=-.12;
  const f=weyl.trace(state,t,k,.46),r=weyl.trace(f.state,f.time,f.k.map(x=>-x),.46,[],f.S);
  if(!f.ok||!r.ok)throw Error('frozen');
  if(f.transitions){N++;maxN=Math.max(maxN,f.transitions);
    errQ=Math.max(errQ,Math.hypot(r.time-t,...state.q.map((v,i)=>v-r.state.q[i])));errK=Math.max(errK,Math.hypot(...r.k.map((v,i)=>v+k[i])));energy=Math.max(energy,f.maxEnergyError);}
 }
 check('rim round trip',N>8&&errQ<.0001&&errK<.001);
 const res={tests,errQ,errK,N,maxN,energy};
 const h=288,W=512;
 const pixels=new Uint8Array(W*h*4),report=[];
 for(const c of [1,299792458]){
  d.setLightSpeed(c);
  for(const [t,j] of [[-16,0],[0,0],[8,0],[24,0],[0,4],[-8,1],[16,2],[20,3]]){
   weyl.seek(t);weyl.view(j);check('t'+t+'c'+c+'v'+j,Math.abs(st().smallZ-.1*t)<1e-10);
   for(let mode=0;mode<=1;mode++){
    d.setSettings({debug:5,rayMode:mode});d.renderOnce({size:[W,h],origin:[0,0],rect:[0,0,W,h]});g.readPixels(0,0,W,h,g.RGBA,g.UNSIGNED_BYTE,pixels);
    const count=[0,0,0,0,0];for(let a=0;a<pixels.length;a+=4)count[pixels[a]]++;
    report.push({t,c,j,mode,count});
   }
  }
 }
 res.report=report;
 d.setLightSpeed(1);d.setSettings({debug:0,rayMode:0});weyl.replay();
 return res;
});
fs.writeFileSync(path.join(here,'qa.json'),JSON.stringify(res,null,1));console.log({...res,tests:res.tests.length,report:res.report.filter(r=>r.count[3]||r.count[4])});
await p.locator('#wZero').click();await wait(100);
assert((await ev(()=>weyl.state().smallZ))===0);
await p.locator('[data-wview="4"]').click();await p.locator('#view').click({position:{x:500,y:300}});await p.keyboard.down('w');await wait(720);await p.keyboard.up('w');await wait(220);
console.log(await ev(()=>({w:weyl.state(),cam:portalDebug.camera.state,fr:portalDebug.camera.frozen})));
await p.keyboard.press('Home');await p.keyboard.press('v');await p.keyboard.press('Space');await p.keyboard.down('w');await wait(400);await p.keyboard.up('w');await wait(500);console.log(await ev(()=>({w:weyl.state(),b:portalDebug.camera.beta,fr:portalDebug.camera.frozen})));
await p.locator('#wReplay').click();await wait(1100);console.log(await ev(()=>({w:weyl.state(),gl:portalDebug.gl.getError()})));
