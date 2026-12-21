const fs=require('fs'),vm=require('vm'),path=require('path');
vm.runInThisContext(fs.readFileSync(path.resolve(__dirname,'../../proper-portal/core.js'),'utf8'));
const {base,admMetric,cross,dot}=globalThis.ProperPortal;
const g={a:.3,h:.6/Math.PI,L:.3,R:2};
// At each point of the disk the shift is a planar rotation with rate w(s).
// Test the native inverse metric's Hamiltonian: dp_i/dlambda = -dH/dq_i.
function H(x,y,s,p){
    const b=base(g,1,[x,y,s]),w=.18*(1-b.f);
    const shift=cross([0,0,w],b.y),zero=[0,0,0];
    const metric=admMetric(b,1,shift,[0,0,0,0],[zero,zero,zero,zero]);
    return dot(p,metric.solve(p))/2;
}
let residual=0;
for(const s of [-.3,-.24,-.10,0,.13,.27,.30]){
  for(const [x,y] of [[.6,-.8],[-1.21,.4],[.13,.34]])for(const p of [[-1.7,.24,-.35,.68],[-1.3,0,0,.83]]){
    const d=1e-4;
    const dx=(H(x+d,y,s,p)-H(x-d,y,s,p))/(2*d),dy=(H(x,y+d,s,p)-H(x,y-d,s,p))/(2*d);
    residual=Math.max(residual,Math.abs(2*(p[1]*dx+p[2]*dy)));
    if(p[1]===0&&p[2]===0)residual=Math.max(residual,Math.hypot(dx,dy));
  }
}
if(residual>1e-9)throw Error('Normal-incidence verification '+residual);
console.log('Native face Hamiltonian checks, max residual =',residual);
