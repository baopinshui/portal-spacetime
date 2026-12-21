const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8');
const scripts=[...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).map(m=>m[2]);
const c=vm.createContext({console,Blob,TextEncoder});for(const code of scripts.slice(0,-1))vm.runInContext(code,c);
const source=html.match(/function advanceSceneTime\(dt,input=\{\}\)\{[\s\S]*?\n\}/)[0];
c.settings={timeScale:100};c.braking=false;vm.runInContext(source,c);
const I=[[1,0,0],[0,1,0],[0,0,1]];
for(const kind of ['static','free-rest','free-moving','thrust','roll','moving-mouth','throat']){
 const mouths=[{center:[0,0,3],basis:I,velocity:[0,0,kind==='moving-mouth'?-.8:0]},{center:[100,0,0],basis:I,velocity:[0,0,0]}];
 const make=()=>{const g=new c.PortalGeometry({R:2,a:.3,h:.12,mouths}),camera=new c.PortalCamera(g,{chart:kind==='throat'?1:0,q:[0,0,0]});camera.mode=kind.startsWith('free')?'free':'static';if(kind==='free-moving')camera._boost([1,0,0],Math.atanh(.6));return {g,camera};};
 const ref=make(),fast=make(),input={thrust:kind==='thrust'?[.1,0,0]:[0,0,0],roll:kind==='roll'?.2:0};
 let updates=0;const update=fast.camera.update;fast.camera.update=function(...args){updates++;return update.apply(this,args)};
 c.geometry=fast.g;c.camera=fast.camera;const dt=.08,elapsed=8,steps=Math.ceil(elapsed/(1/120));
 for(let i=0;i<steps&&!ref.camera.frozen;i++)ref.camera.update(elapsed/steps,input);
 c.advanceSceneTime(dt,input);
 const near=(a,b)=>assert(Math.abs(a-b)<2e-8,`${kind}: ${a} != ${b}`);
 assert.equal(fast.camera.state.chart,ref.camera.state.chart);assert.equal(fast.camera.transitions,ref.camera.transitions);
 for(const key of ['coordinateTime','properTime'])near(fast.camera[key],ref.camera[key]);
 fast.camera.state.q.forEach((v,i)=>near(v,ref.camera.state.q[i]));fast.camera.U.forEach((v,i)=>near(v,ref.camera.U[i]));fast.camera.E.flat().forEach((v,i)=>near(v,ref.camera.E.flat()[i]));
 assert.equal(updates,['static','free-rest','throat'].includes(kind)?0:steps);
 if(kind==='moving-mouth')assert(fast.camera.transitions>0,'moving mouth must still sweep resting camera');
 console.log('PASS',kind,{updates,transitions:fast.camera.transitions});
}
