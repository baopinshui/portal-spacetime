const fs=require('fs'),path=require('path'),vm=require('vm');
const w=__dirname,old=path.join(w,'../chapter-six-matched-flip'),read=p=>fs.readFileSync(p,'utf8');
const html=read(path.join(old,'scene.html')),env=vm.createContext({Blob,TextEncoder,structuredClone,performance,console});
for(const s of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(s[2],env);
const start=html.indexOf('const {cfg,last}=',html.indexOf('window.beginMatched='));
const pre=html.slice(start,html.indexOf('  cancelAnimationFrame(raf);paused=true;',start));
const cfg=vm.runInContext('(()=>{const settings={};'+pre+'return cfg;})()',env);
const P=env.ProperPortal,previous=JSON.parse(read(path.join(old,'delivery/scene.json'))).samples.at(-1);
const tracks=cfg.mouths.map(m=>new P.Track(m,2.3,{R:2,a:.3}));
const begin=585.2, specs=tracks.map((tr,i)=>{
 const s=tr.centerAt(begin);
 return {tau:s.tau,location:s.z.slice(1),basis:s.F.slice(1).map(f=>f.slice(1)),
  radius:i===1?1.42:1.05,orbit:i===1?.143:-.116,flip:i===1?.194:-.164,roll:i===1?.283:.239,
  radial:i===1?[-.506,0,.862]:[-.89,0,-.456]};
});
if(process.argv[2]!=='verify'){
 fs.writeFileSync(path.join(w,'base.json'),JSON.stringify({cfg,previous,specs}));
}else{
 const revised=JSON.parse(read(path.join(w,'input.json'))),samples=[];
 for(const [i,m] of revised.cfg.mouths.entries()){
  const tr=new P.Track(m,2.3,{R:2,a:.3}),spec=specs[i],x=[...spec.radial],er=P.mul(x,1/P.norm(x));
  const ctr=P.sub(spec.location,P.mul(er,spec.radius));
  const first=tr.at(spec.tau);let maxRadial=0,maxVertical=0;
  for(let u=0;u<=80;u+=.1){
   const p=tr.at(spec.tau+u),r=P.sub(p.z.slice(1),ctr);
   maxRadial=Math.max(maxRadial,Math.abs(Math.hypot(r[0],r[2])-spec.radius));maxVertical=Math.max(maxVertical,Math.abs(r[1]));
  }
  const camera=JSON.parse(read(path.join(w,'master/scene.json'))).samples;
  function received(row){
   let t=row.T;
   for(let n=0;n<14;n++)t=row.T-P.norm(P.sub(tr.centerAt(t).z.slice(1),row.q));
   const p=tr.centerAt(t);return p.tau-spec.tau;
  }
  const emission=[received(camera[0]),received(camera.at(-1))];
  const phase=u=>u<0?0:u-2.75;
  const turns=spec.orbit*phase(emission[1])/(2*Math.PI);
  if(maxRadial>.008||maxVertical>.015||Math.abs(turns)<.97)throw Error(JSON.stringify({i,maxRadial,maxVertical,turns}));
  samples.push({i,emission,turns,maxRadial,maxVertical,join:P.norm(P.sub(first.z.slice(1),spec.location)),tail:tr.samples.at(-1).F[0],size:tr.samples.length});
 }
 console.log(JSON.stringify(samples));
}
