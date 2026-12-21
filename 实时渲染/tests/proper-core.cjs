const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert'),base=path.join(__dirname,'..');
const html=fs.readFileSync(path.join(base,'proper-portal/original-v3-before-proper.html'),'utf8'),c=vm.createContext({console,Blob,TextEncoder});
for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
for(const name of ['core','geometry'])vm.runInContext(fs.readFileSync(path.join(base,'proper-portal/'+name+'.js'),'utf8'),c);
const P=c.ProperPortal,params={R:2,a:.3,h:.12},mouths=[{center:[-10,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0],clock:0},{center:[10,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[.2,.05,0],clock:0,motion:{keys:[{tau:0},{tau:4,a:[.012,.005,-.014],omega:[.03,.08,-.01]},{tau:8,a:[-.01,.008,0],omega:[.03,-.05,.04]},{tau:12}]}}];
const g=new c.PortalGeometry({...params,mouths});P.setup(g);
const near=(a,b,e=1e-7)=>assert(Math.abs(a-b)<e,`${a} != ${b}`);
for(const t of [-4,0,2,6,12,16]){const s=g.proper.tracks[1].at(t);for(let i=0;i<4;i++)for(let j=0;j<4;j++)near(P.md(s.F[i],s.F[j]),i===j?(i===0?-1:1):0,1e-10);const y=[.3,.4,.6],X=g.worldEvent(1,t,y),Y=g.localEvent(1,X.time,X.q);near(Y.time,t,1e-8);Y.q.forEach((x,i)=>near(x,y[i],1e-8));}
let worst=0;
for(const chart of [1,2,3])for(const t of [1,3,6,10]){const st={chart,q:chart===3?[.07,.31,.24]:[.31,.24,.07]},M=P.metric(g,st,t),z=[t,...st.q],k=[.9,.13,-.22,.3],dg=z.map((_,j)=>{const a=z.slice(),b=z.slice(),h=1e-5;a[j]+=h;b[j]-=h;const A=P.metric(g,{...st,q:a.slice(1)},a[0]).g,B=P.metric(g,{...st,q:b.slice(1)},b[0]).g;return A.map((r,i)=>r.map((x,l)=>(x-B[i][l])/(2*h)));}),lo=Array(4).fill(0);for(let a=0;a<4;a++)for(let b=0;b<4;b++)for(let d=0;d<4;d++)lo[a]+=.5*(dg[b][a][d]+dg[d][a][b]-dg[a][b][d])*k[b]*k[d];const err=P.norm(P.sub(M.solve(lo),M.gamma(k)));worst=Math.max(worst,err);assert(err<3e-7,JSON.stringify({chart,t,err}));const frame=M.toFrame(k),back=M.toCoord(frame);back.forEach((x,i)=>near(x,k[i]));}
const st={chart:1,q:[.2,.1,0]},r=g.advance4(st,5,[1.1,.1,.1,-.4],.7,[[0,1,0,0]]);assert(r.ok,r.reason);assert(Number.isFinite(r.time));near(P.md(r.k,r.k),P.md([1.1,.1,.1,-.4],[1.1,.1,.1,-.4]),5e-6);
console.log('PASS proper clock / Lorentz frames / event roundtrip / full connection / timelike crossing',{worst,transitions:r.transitions,normError:r.maxEnergyError});
module.exports={c,g,P};
// Inertial limits retain the actual original functions, not merely an
// approximation to their equations. Past displacement cannot enter the metric.
const gi=new c.PortalGeometry({...params,h:g.h,mouths:mouths.map(m=>({...m,motion:undefined}))});P.setup(gi);assert(!gi.proper.active);for(const [name,fn] of Object.entries(P.original))assert.strictEqual(gi[name],fn,name);
for(const chart of [1,2,3]){const st={chart,q:chart===3?[.05,.3,.4]:[.2,.1,.05]},A=P.metric(g,st,20),B=P.metric(gi,st,20);A.g.flat().forEach((x,i)=>near(x,B.g.flat()[i],1e-13));}
// A normal acceleration can be legal even when a spherical radius bound would
// reject it; the rounded disk support is used instead.
const narrow=new c.PortalGeometry({...params,mouths:[mouths[0],{...mouths[1],motion:{keys:[{tau:0},{tau:.05,a:[0,0,1]},{tau:.1}]}}]});assert(P.setup(narrow).active);
const flip={...mouths[1],motion:{keys:[{tau:0},{tau:1,omega:[0,1,0]},{tau:2}]}};
assert(P.setup(new c.PortalGeometry({...params,mouths:[mouths[0],flip]})).active);
const roll={...flip,motion:{keys:[{tau:0},{tau:1,omega:[0,0,1]},{tau:2}]}};
assert(P.setup(new c.PortalGeometry({...params,mouths:[mouths[0],roll]})).active);
console.log('PASS exact inertial dispatch / no displacement memory / finite and zero thickness rotation bounds');
