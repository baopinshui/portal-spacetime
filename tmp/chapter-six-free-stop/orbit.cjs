const fs=require('fs'),path=require('path'),vm=require('vm');
const load=(file)=>fs.readFileSync(path.join(__dirname,'..',file),'utf8');
const context=vm.createContext({console,Blob,TextEncoder});
const scripts=[...load('chapter-six-a-still/scene.html').matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!m[1].includes('x-shader'));
for(const m of scripts.slice(0,-1))vm.runInContext(m[2],context);
const cfg=JSON.parse(load('chapter-six-intuition/delivery/scene.json')),g=new context.PortalGeometry({...cfg.params,mouths:cfg.mouths});
context.ProperPortal.setup(g);
const last=JSON.parse(load('chapter-six-sweep-split/cache/left/scene.json')).last;
const cam=new context.PortalCamera(g,last.state);
Object.assign(cam,{state:last.state,coordinateTime:last.T,U:last.U,E:last.E,properTime:0,mode:'free'});
const out=[];
for(let i=542;i<2250;i++){
 if(i>542)cam.update(1/60,{thrust:[0,0,0]});
 if(cam.frozen)throw Error(cam.lastError);
 out.push({i,T:cam.coordinateTime,c:cam.state.chart,q:cam.state.q.slice(),U:cam.U.slice(),v:Math.hypot(...cam.U.slice(1))/cam.U[0]});
}
fs.writeFileSync(path.join(__dirname,'orbit.json'),JSON.stringify(out));
let c=-1;for(const r of out){if(c!==r.c||[575,600,620,650,680,700,750,780,800,840,860,900,941,980,1071,1200,1400,1600,2000].includes(r.i))console.log(r.i,r.c,'q',r.q.map(v=>+v.toFixed(7)),'v',r.v.toFixed(9));c=r.c;}
