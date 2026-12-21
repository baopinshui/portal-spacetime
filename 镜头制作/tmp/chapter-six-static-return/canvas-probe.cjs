const fs=require('fs'),path=require('path'),os=require('os'),vm=require('vm');
const work=__dirname, root=path.resolve(work,'../..'), cache=path.join(os.tmpdir(),'portal-ch6-static-return');
const cfg=JSON.parse(fs.readFileSync(path.join(root,'tmp/chapter-six-intuition/delivery/scene.json'),'utf8'));
const html=fs.readFileSync(path.join(root,'tmp/chapter-six-axis-flight/scene.html'),'utf8');
const mod=vm.createContext({console,Blob,TextEncoder,structuredClone,performance});
for(const s of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(s[2],mod);
const geometry=new mod.PortalGeometry({...cfg.params,mouths:cfg.mouths});
mod.ProperPortal.setup(geometry);
const last=JSON.parse(fs.readFileSync(path.join(work,'../chapter-six-level-entry/level-trajectory.json'),'utf8')).last;
function newCamera(){
 const c=new mod.PortalCamera(geometry,last.state);c.setMode('free');c.U=last.U.slice();c.E=last.E.map(e=>e.slice());c.coordinateTime=last.T;c.properTime=last.tau;return c;
}
Object.assign(mod,{cfg,geometry,makeCamera:newCamera,work,cache});

const {frames}=JSON.parse(fs.readFileSync(path.join(cache,'route.json')));for(const i of [105,154,210,274,371]){
 const p=frames[i],g=geometry,k=p.E[2].map((x,i)=>x-p.U[i]);const hit=g.intersectMouth4(0,p.state.q,p.T,k,10);
 console.log(i,JSON.stringify({chart:p.state.chart,q:p.state.q,f:p.E[2],local:p.state.chart===0?g.localEvent(0,p.T,p.state.q).q:null,hit:hit?[hit.t,hit.p]:null}));
}
