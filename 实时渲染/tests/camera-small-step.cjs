const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8'),c=vm.createContext({console,Blob,TextEncoder});
for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
const g=new c.PortalGeometry({R:2,a:.3,h:.12}),near=(a,b,tol=2e-11)=>assert(Math.abs(a-b)<tol,`${a} != ${b}`);
// Exact frozen event from portal_scene (2).json: the spatial solve accepts a
// sub-tolerance displacement, while a nonzero affine interval still elapses.
const state={chart:1,q:[.7848275177151115,-1.1763962985015854,.00502681993732148]},k=[1,6.673026007937758e-15,-1.1093064161386242e-14,-1.1612860379445239e-12],dt=.007866666666658905;
const original=g.advance4(state,905.4391000000584,k,dt);
assert(original.ok,original.reason);near(original.travelled,dt);near(original.remaining,0);near(original.time,905.4391000000584+dt);
let cases=0;
for(const chart of [1,2,3])for(const speed of [0,1e-16,1e-15,1e-14,1e-12,1e-10,1e-8,.01])for(const interval of [.001,dt,.1]){
 const st={chart,q:chart===3?[.01,.2,.5]:state.q.slice()},U=[Math.hypot(1,speed),0,0,speed],aux=[[0,1,0,0],[0,0,1,0]];
 const r=g.advance4(st,1,U,interval,aux);assert(r.ok,r.reason);near(r.travelled,interval);near(r.remaining,0);near(r.time,1+U[0]*interval);assert(r.state.q.every(Number.isFinite));
 if(chart<3)r.state.q.forEach((v,i)=>near(v,st.q[i]+U[i+1]*interval));cases++;
}
// Exponentially decaying input must finish releasing and allow later movement.
const camera=new c.PortalCamera(g,state),smooth=new c.PortalInput.Smoother();camera.mode='static';camera.speed=5.080800039870417;smooth.keys=[0,0,1e-5,0];
let released=false;for(let i=0;i<600;i++){
 const input=smooth.step(1/60,[0,0,0,0],.18,.12);camera.update(4/60,input);assert(!camera.frozen,camera.lastError);released=true;
}
assert(released);near(camera.properTime,40,1e-9);const before=camera.state.q.slice();camera.update(1/60,{thrust:[1,0,0]});assert(!camera.frozen);assert(Math.hypot(...before.map((x,i)=>camera.state.q[i]-x))>.01);
// A genuine failed integration must still report failure and partial elapsed time.
const limited=new c.PortalGeometry({R:2,a:.3,h:.12});limited.maxSteps=1;
const partial=limited.advance4({chart:3,q:[0,0,0]},0,[Math.SQRT2,1,0,0],100);assert(!partial.ok);assert(partial.travelled<100&&partial.remaining>0);
console.log(`PASS: exact saved failure, ${cases} small-step cases, 10 seconds of input release and resumed movement; failed solves remain failures`);
