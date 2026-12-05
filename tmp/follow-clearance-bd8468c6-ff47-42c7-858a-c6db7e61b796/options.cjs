const {keys,core,audit,clearance,doc}=require('./audit.cjs');
function pathFor(x,z,y=0){const k=structuredClone(keys),d=[x+1.75,y,z-.8];for(const field of ['position','in','out'])for(let j=0;j<3;j++)k[2][field][j]+=d[j];return k;}
for(const x of [-1.75,-1.25,-.75])for(const z of [2.5,3.2,4.0]){const k=pathFor(x,z);const a=audit(k);const vmax=Math.max(...Array.from({length:1181},(_,i)=>Math.hypot(...core.path(k,i/60).velocity)));console.log(x,z,a.min.toFixed(3),a.closest,vmax.toFixed(4),[4,5,6,7,8,9,10,11].map(t=>clearance(k,t).toFixed(1)).join(' '));}
module.exports=pathFor;
