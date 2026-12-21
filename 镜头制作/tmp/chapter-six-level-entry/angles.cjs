const fs=require('fs'),path=require('path'),os=require('os'),vm=require('vm');
const work=__dirname, root=path.resolve(work,'../..'), cache=path.join(os.tmpdir(),'portal-ch6-level-entry');
const cfg=JSON.parse(fs.readFileSync(path.join(root,'tmp/chapter-six-intuition/delivery/scene.json'),'utf8'));
const html=fs.readFileSync(path.join(cache,'scene.html'),'utf8');
const mod=vm.createContext({console,Blob,TextEncoder,structuredClone,performance});
for(const s of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(s[2],mod);
const geometry=new mod.PortalGeometry({...cfg.params,mouths:cfg.mouths});
mod.ProperPortal.setup(geometry);
const last=JSON.parse(fs.readFileSync(path.join(cache,'cache/full/scene.json'),'utf8')).last;
function newCamera(){
 const c=new mod.PortalCamera(geometry,last.state);c.setMode('free');c.U=last.U.slice();c.E=last.E.map(e=>e.slice());c.coordinateTime=last.T;c.properTime=last.tau;return c;
}
Object.assign(mod,{cfg,geometry,makeCamera:newCamera,work,cache});
const src=fs.readFileSync(path.join(work,'route.js'),'utf8');

for(const tilt of [-.95,-.8,-.65])for(const turn of [1.2,1.8,2.5])for(const swing of [1.18,1.24,1.30]){
 const n=[Math.cos(swing),0,Math.sin(swing)];
 const t=src.replaceAll('thrust:[1,0,0]','thrust:'+JSON.stringify(n)).replaceAll('?.32*Math.sin','?.52*Math.sin').replace('j<650','j<1100').replace('exteriorTurn=6.5','exteriorTurn='+turn).replace('tilt=-.7','tilt='+tilt);
 try{
  const r=vm.runInContext(t+'\nrunRoute(makeCamera(),cfg)',mod);
  const p=r.frames[230],u=p.U,e=p.E[2],f=e.slice(1).map((v,i)=>v-u[i+1]*e[0]/(1+u[0])),v=u.slice(1),ang=Math.acos(Math.min(1,f.reduce((s,x,i)=>s+x*v[i],0)/Math.hypot(...v)))*180/Math.PI;
  console.log('success',turn,tilt,swing,ang.toFixed(1),r.audit.maxBeta.toFixed(2),r.audit.notes.map(n=>n.t));
 }catch(e){}
}

