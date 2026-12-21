const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(path.join(__dirname,'../portal_realtime_v3_3.html'),'utf8'),c=vm.createContext({console,Blob,TextEncoder});
for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
const D=c.PortalDiagram,M=c.PortalStudioCore,I=[[1,0,0],[0,1,0],[0,0,1]],mouths=[{center:[0,0,0],basis:I,velocity:[0,0,0]},{center:[40,0,0],basis:I,velocity:[0,0,0]}];
const near=(a,b,tol=2e-6)=>assert(Math.abs(a-b)<tol,`${a} != ${b}`),vec=(a,b,tol)=>a.forEach((x,i)=>near(x,b[i],tol));
let count=0;
function check(g,state,v){
 v=M.unit(v);const camera={state,coordinateTime:0,U:[1,0,0,0],E:[[0,1,0,0],[0,0,1,0],[0,...v]]},actual=D.marker(camera,g,0,1),dq=g.dq(state,v),eps=1e-7;
 const offset=sign=>D.marker({...camera,state:{...state,q:state.q.map((x,i)=>x+sign*eps*dq[i])}},g,0,1).left;
 const a=offset(-1),b=offset(1);vec(actual.direction,b.map((x,i)=>(x-a[i])/(2*eps)));count++;
}
for(const p of [{R:2,a:.3,h:.12},{R:2,a:.16,h:1.2},{R:.5,a:.06,h:2.4}]){
 const g=new c.PortalGeometry({...p,mouths});
 for(const v of [[1,0,0],[0,1,0],[0,0,1],[.2,-.3,.8]]){
  for(const state of [{chart:0,q:[.8,.3,2]},{chart:1,q:[.8,.3,p.h*.6]},{chart:2,q:[.8,.3,-p.h*.6]},{chart:3,q:[p.h*.3,.4,.8]}])check(g,state,v);
  if(p.h>p.a){const root=p.h*Math.acos(p.a/p.h),st={chart:3,q:[root+.0001,.3,.8]},patch=g.toPatch(st,v,[]);if(patch)check(g,patch.state,patch.dir);}
  if(p.h>p.R+p.a){const st={chart:3,q:[.3,Math.acos(-p.R/(p.a-p.h*Math.cos(.3/p.h)))+.0001,.8]};
   const axis=g.toAxis(st,v,[]);if(axis)check(g,axis.state,axis.dir);
   const dev=g.toDev(st,v,[]);if(dev)check(g,dev.state,dev.dir);
  }
 }
}
const g=new c.PortalGeometry({R:2,a:.3,h:.12,mouths}),camera={state:{chart:0,q:[1,0,3]},coordinateTime:0,U:[1,0,0,0],E:[[0,1,0,0],[0,0,0,1],[0,0,1,0]]};
vec(D.marker(camera,g,0).direction,[0,0,0]); // Pure azimuth is absent from this submanifold.
camera.U=[1.25,.75,0,0];camera.E[2]=[0,0,0,1];
vec(D.marker(camera,g,0,0).direction,[-.6,-.8,0]);vec(D.marker(camera,g,0,1).direction,[0,-1,0]);
const actual=D.marker(camera,g,0,0);assert(D.state(null,0,actual,g).markerDirection);assert.equal(D.state({keys:[{t:0,marker:[0,0,0]}]},0,actual,g).markerDirection,null);
// A moving mouth requires transforming the time component as well as space.
g.mouths[0].velocity=[.6,0,0];camera.U=[1,0,0,0];vec(D.marker(camera,g,0,0).direction,[.6,-.8,0]);
console.log(`PASS: ${count} embedding derivatives across exterior, faces, rim and singular charts; azimuth removal, ray families, moving mouths and independent inserts`);
