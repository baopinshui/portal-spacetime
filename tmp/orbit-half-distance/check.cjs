const fs=require('fs'),path=require('path'),dir=path.resolve('tests'),req=require('module').createRequire(dir+'/units-elastic.cjs');
const harness=fs.readFileSync(dir+'/units-elastic.cjs','utf8').split('let base=D.getState()')[0];
const s=Function('require','__dirname',harness+';return D.getState()')(req,dir);
let best=[Infinity,''];const samples=8192;
for(let i=0;i<samples;i++){
 const a=2*Math.PI*i/samples,q=[4+12.8*Math.sin(a),7,-10+12.8*Math.cos(a)];
 function add(d,name){if(d<best[0])best=[d,name]}
 for(const m of s.mouths)add(Math.hypot(...q.map((v,j)=>v-m.center[j]))-(s.params.R+s.params.a+s.params.h),'mouth');
 for(const o of s.objects){
 const diff=q.map((v,j)=>Math.abs(v-o.position[j]));
 let d;
 if(o.type==='plane')d=diff[1];
 else if(o.id==='loopClock')d=diff[1]-Math.hypot(...o.size);
 else if(o.type==='sphere'||o.type==='arrow')d=Math.hypot(...diff)-(o.type==='sphere'?o.size[0]:Math.hypot(...o.size));
 else d=Math.hypot(...diff.map((v,j)=>Math.max(0,v-o.size[j])));
 add(d,o.id);
 }}
const lower=best[0]-Math.PI*12.8/samples; console.log('minimum conservative clearance',lower,best[1]);if(lower<0.25)process.exit(1);
