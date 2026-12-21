const fs=require('fs'),path=require('path'),os=require('os'),vm=require('vm');
const work=__dirname, root=path.resolve(work,'../..'), cache=path.join(os.tmpdir(),'portal-ch6-unhurried-passage');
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
const begin=performance.now();const result=vm.runInContext(src+'\nrunRoute(makeCamera(),cfg)',mod);
console.log(JSON.stringify(result.audit,null,2));
if(process.argv.includes('--save'))fs.writeFileSync(path.join(cache,'route.json'),JSON.stringify(result));
