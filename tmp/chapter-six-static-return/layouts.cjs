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
const src=fs.readFileSync(path.join(work,'route.js'),'utf8');

for(const [range,tilt] of [[1.7,.85],[1.85,.98],[2.05,1.05],[2.6,-1.1],[2.9,-.95],[3.0,-.75],[3.4,-.65],[3.5,-.6],[3.5,-.85],[3.4,-1.1],[3.25,-1.0],[3.2,-.85]]){
 const t=src.replace('range=1.36','range='+range).replace('tilt=.59','tilt='+tilt);
 try{
 const r=vm.runInContext(t+'\nrunRoute(makeCamera(),cfg)',mod);
 console.log(range,tilt,'enter/exit',r.audit.entryA.toFixed(2),r.audit.exitB.toFixed(2));
 fs.writeFileSync(path.join(cache,'launch-'+range+'_'+tilt+'.json'),JSON.stringify(r.frames[154]));
 }catch(e){console.log(range,tilt,e.message.slice(0,80))}
}
