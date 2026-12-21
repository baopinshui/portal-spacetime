const fs=require('fs'),path=require('path');
const {cfg,geometry,fresh,add,sub,mul}=require('../chapter-six-horizon-flight/physics.cjs');
const ref=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (9).json','utf8'));
const a=ref.camera, q=add(cfg.mouths[1].center,sub(a.state.q,ref.mouths[1].center));
const c=fresh(q,a.E[2].slice(1),845); c.U=a.U.slice(); c.E=a.E.map(e=>e.slice());
const sample=(tau)=>({tau,T:c.coordinateTime,q:c.state.q,c:c.state.chart,U:c.U,E:c.E,rest:c._restDirections(),frozen:c.frozen});
let rec=[sample(0)],i=0,tau=0,last=0;
const gap=(c0)=>Math.abs(c0.state.q[2]);
while(i++<300000&&!c.frozen&&tau<100){
 const dt=c.state.chart===0?.005:Math.min(.001,.008/c.U[0]); c.update(dt,{thrust:[0,0,0]}); tau+=dt;
 if(c.state.chart!==last||c.state.chart>0 && (i%40===0||c.U[0]>5000)||c.frozen){rec.push(sample(tau));if(c.state.chart!==last){console.log('entry',rec.at(-1));last=c.state.chart;}}
 if(c.U[0]>5000) break;
}
console.log('last',rec.at(-1),'samples',rec.length);
fs.writeFileSync(path.join(__dirname,'ref-native.json'),JSON.stringify(rec));
