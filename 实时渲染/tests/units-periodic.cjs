const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync('portal_realtime_v3_3.html','utf8'),c=vm.createContext({console,Blob,TextEncoder});
for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
const src=fs.readFileSync('proper-portal/units-app.js','utf8');vm.runInContext(src.slice(src.indexOf('function unitsSegment('),src.indexOf('function packUnitsScene(')),c);
const scene=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (7).json','utf8'));
const g=new c.PortalGeometry({...scene.params,mouths:scene.mouths}),W=c.ClockWorldlines,obj=scene.objects.find(o=>o.loopPair!==undefined),r=W.build(obj,g),P=r.period;
let checks=0,worst=0;
for(const n of [-100000,-3,-1,0,1,3,100000])for(const phase of [0,.15,.33,.5,.72,.99])for(const unitC of [1,299792458]){
 const T=(n+phase)*P,segments=r.segments.map(s=>c.unitsSegment(s,T,unitC));
 for(const s of r.segments){let lo=s.properMin,hi=s.properMax;for(const plane of s.clipPlanes){const a=plane.n.reduce((v,x,i)=>v+x*s.U[i],0),b=plane.c+plane.n.reduce((v,x,i)=>v+x*s.O[i],0);if(a>0)lo=Math.max(lo,-b/a);else if(a<0)hi=Math.min(hi,-b/a);}const local=(lo+hi)/2,ref=s.O.map((x,i)=>x+s.U[i]*local),time=n*P+ref[0],event=[time,...ref.slice(1).map((x,i)=>x+(i===0?2:0))],K=[0,-1,0,0];
  const original=W.intersect(s,event,K),packed=W.intersect(segments[r.segments.indexOf(s)],[time-T,...event.slice(1)],K);
  assert.equal(!!packed,!!original,`missing periodic segment at ${n}, ${phase}`);
  if(original){const e=Math.abs(original.lambda-packed.lambda);worst=Math.max(worst,e);assert(e<2e-8);assert(Math.abs(original.proper/unitC-(packed.proper/unitC+segments[r.segments.indexOf(s)].unitReading))<2e-8);checks++;}
 }
}
assert(checks>100);console.log('PASS periodic epoch rebasing, material frames, clipping and clock readings',{checks,worst,cycles:100000});
