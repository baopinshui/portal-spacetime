const fs=require('fs'), path=require('path'), vm=require('vm');
const w=__dirname;
const cfg=JSON.parse(fs.readFileSync(path.join(w,'configuration.json'),'utf8'));
const html=fs.readFileSync(path.join(w,'../../portal_realtime_v3_3.html'),'utf8');
const env=vm.createContext({Blob,TextEncoder,structuredClone,performance,console});
const modules=[...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1);
for (const m of modules) vm.runInContext(m[2],env);
const geometry=new env.PortalGeometry({...cfg.params,mouths:cfg.mouths});
env.ProperPortal.setup(geometry);
const basis=cfg.mouths[1].basis, B=cfg.mouths[1].center;
const add=(a,b)=>a.map((v,i)=>v+b[i]), sub=(a,b)=>a.map((v,i)=>v-b[i]), mul=(v,s)=>v.map(x=>x*s);
const norm=v=>Math.hypot(...v), unit=v=>mul(v,1/norm(v)), dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
function fresh(q,forward,T){
  const c=new env.PortalCamera(geometry,{chart:0,pair:0,q});
  c.reset({chart:0,pair:0,q},forward,[0,1,0]);c.coordinateTime=T;c.properTime=T;c.setMode('free');return c;
}
function step(c,dt) {
  const n=Math.ceil(dt*120);
  for(let j=0;j<n;j++){c.update(dt/n,{thrust:[0,0,0]});if(c.frozen)throw Error(c.lastError);}
}
function bPoint(x,y,z){return add(B,add(add(mul(basis[0],x),mul(basis[1],y)),mul(basis[2],z)));}
function trial(x,speed){
  const c=fresh(bPoint(x,0,.48),mul(basis[2],-1),73);c._boost([0,0,1],Math.atanh(speed));
  const events=[];
  for(let i=0;i<3600;i++){
    const prev=c.state.chart;step(c,1/100);
    if(c.state.chart!==prev){
      events.push([i/100,c.state.chart,c.beta,c.state.q.map(t=>+t.toFixed(3))]);
      if(events.length===3)break;
    }
  }
  console.log(x,speed,JSON.stringify(events));
}
if(require.main===module) for(const x of [-1.3,-1.05,-1,-.95,-.8,.8,.95,1,1.05,1.3])trial(x,.16);
module.exports={fresh,step,bPoint,cfg,geometry,basis,B,add,sub,mul,norm,unit,dot};
