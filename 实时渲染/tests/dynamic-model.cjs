const fs=require('fs'),vm=require('vm'),assert=require('assert');
vm.runInThisContext(fs.readFileSync(require('path').join(__dirname,'../dynamic-lab/model.js'),'utf8'));
const D=DynamicPortal,c={...D.cfg},max={gamma:0,tidalFlat:0,metricPeriod:0};
for(let kind=0;kind<4;kind++)for(const chart of [1,2,3])for(const t of [0,13,89,207]){
 const z=[t,.31,.27,.12],k=[1,.12,-.17,.22],G=D.geometry(kind,z,chart,c),dg=D.metricDerivative(kind,z,chart,c),lo=Array(4).fill(0);
 for(let a=0;a<4;a++)for(let b=0;b<4;b++)for(let j=0;j<4;j++)lo[a]+=.5*(dg[b][a][j]+dg[j][a][b]-dg[a][b][j])*k[b]*k[j];
 const expected=D.mv(G.inv,lo),actual=G.gamma(k),err=D.norm(D.sub(expected,actual));max.gamma=Math.max(max.gamma,err);assert(err<3e-5,JSON.stringify({kind,chart,t,err,expected,actual}));
 assert(G.inv[0][0]<0);assert(G.lapse>.5);
}
for(let kind=0;kind<4;kind++){const z=[12,.2,.1,Math.PI*c.h/2+1],v=[.01,.02,-.2],T=D.tidal(kind,z,v,c);max.tidalFlat=Math.max(max.tidalFlat,T.norm);assert(T.norm<2e-6,JSON.stringify({kind,T}));}
const m0=D.motion(0,c);assert(Math.abs(m0.theta)<1e-12);assert(Math.abs(m0.speed-c.omega)<1e-12);
for(const t of [-1000,-33,0,11,400]){const a=D.motion(t,c),b=D.motion(t+a.period,c);assert(Math.abs(a.theta-b.theta)<1e-10);assert(Math.abs(a.speed-b.speed)<1e-10);}
for(let i=0;i<=100;i++){const t=(i/100)*m0.period,z=[t,.3,.2,.1];for(let kind=0;kind<4;kind++){const g=D.geometry(kind,z,1,c);assert(g.lapse>.5);}}
// Original zero-speed limit and stationary angle-symmetric channel.
const t0=D.motion(0).period;
for(const chart of [1,3]){const z=[0,.25,.3,.1],a=D.geometry(2,z,chart,c).g,b=D.geometry(2,[1,...z.slice(1)],chart,c).g;assert(D.norm(D.sub(a.flat(),b.flat()))<1e-12);}
console.log('PASS dynamic geometry: analytic connection vs metric derivatives, flat rotating/accelerating exteriors, regular lapse, motion period and zero-winding phase',max);
