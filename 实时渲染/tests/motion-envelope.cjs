const fs=require('fs'),vm=require('vm'),assert=require('assert'),{c,P}=require('./proper-runtime.cjs')();
const source=fs.readFileSync('proper-portal/units-app.js','utf8'),I=[[1,0,0],[0,1,0],[0,0,1]],params={R:2,a:.3,h:.12};
const scope=vm.createContext({params,ProperPortal:P,Math,Map,unitsEpoch:0});vm.runInContext(source.slice(source.indexOf('function unitsMouthBounds'),source.indexOf('function syncUnitsProperTexture')),scope);
let checks=0,worst=Infinity;
for(const motion of [
 {keys:[{tau:0},{tau:3,a:[.018,-.012,.02],omega:[.05,.1,-.04]},{tau:7,a:[-.02,.014,-.01],omega:[-.04,.06,.07]},{tau:10}]},
 {mode:'loop',keys:[{tau:0,omega:[0,.16,0]},{tau:2*Math.PI/.16,omega:[0,.16,0]}]}
]){
 const g=new c.PortalGeometry({...params,mouths:[{center:[-20,0,0],basis:I},{center:[10,0,0],basis:I,velocity:[.25,-.1,.15],motion}]});P.setup(g);scope.geometry=g;
 const tr=g.proper.tracks[1],mouth=scope.unitsMouthBounds(tr),s={attachedMouth:1,attachedPosition:[0,3,0],size:[.38,.5,.08]},marker=scope.unitsMarkerBounds(s),v=tr.loop?[0,...tr.drift]:[0,0,0,0];
 const contains=(lo,hi,z)=>{for(let j=0;j<4;j++){const d=Math.min(z[j]-lo[j],hi[j]-z[j]);worst=Math.min(worst,d);assert(d>=-1e-9,JSON.stringify({j,d,z,lo,hi}));checks++;}};
 for(let i=0;i<tr.samples.length-1;i+=Math.max(1,Math.floor(tr.samples.length/80)))for(let step=0;step<=8;step++){
  const p=tr.at(tr.start+(i+step/8)*tr.dt),world=q=>p.z.map((x,j)=>x+p.F.slice(1).reduce((a,f,k)=>a+f[j]*q[k],0)),shift=z=>z.map((x,j)=>x-v[j]*z[0]);
  for(let j=0;j<16;j++){const b=2*Math.PI*j/16,q=[(params.R+params.a)*Math.cos(b),(params.R+params.a)*Math.sin(b),0];contains(mouth.lo,mouth.hi,shift(world(q)));for(const z of [-params.a,params.a])contains(mouth.lo,mouth.hi,shift(world([params.R*Math.cos(b),params.R*Math.sin(b),z])));}
  for(let bits=0;bits<8;bits++){const q=s.attachedPosition.map((x,j)=>x+(bits>>j&1?1:-1)*s.size[j]*1.8);contains(marker[0],marker[1],shift(world(q)));}
 }
}
console.log('PASS interpolated moving mouth/marker envelopes',{checks,worst});
