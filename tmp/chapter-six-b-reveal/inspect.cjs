const fs=require('fs'),path=require('path'),vm=require('vm');
const load=(file)=>fs.readFileSync(path.join(__dirname,'..',file),'utf8');
const context=vm.createContext({console,Blob,TextEncoder});
const scripts=[...load('chapter-six-a-still/scene.html').matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!m[1].includes('x-shader'));
for(const m of scripts.slice(0,-1))vm.runInContext(m[2],context);
const cfg=JSON.parse(load('chapter-six-intuition/delivery/scene.json')),g=new context.PortalGeometry({...cfg.params,mouths:cfg.mouths});
context.ProperPortal.setup(g);
const c=JSON.parse(load('chapter-six-a-still/delivery/scene.json')).samples.at(-1)[1],T=c.T-(592-510)*.074*.025;
const {mul,dot,sub,cross}=context.ProperPortal;
for(const slope of [1.1,.7,.2,0]){
 const initial={chart:0,pair:0,q:c.eye},last=g.advance4(initial,T,[slope,...c.f],11.1,[[1,0,0,0],[0,...cross(c.f,[0,1,0])],[0,0,1,0],[0,...c.f]]);
 let groups=[],current=-1;
 for(let s=0;s<=11.15;s+=.1){const v=g.advance4(initial,T,[slope,...c.f],s,[]);const key=v.transitions;if(key!==current){current=key;groups.push([s.toFixed(1),v.state.chart,key]);}}
 console.log(slope,last.ok,last.state,last.time,'side',dot(sub(last.state.q,cfg.mouths[1].center),cfg.mouths[1].basis[2]),'U',last.vectors[0],'k',last.k,groups);
}
