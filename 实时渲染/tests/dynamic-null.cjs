const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
vm.runInThisContext(fs.readFileSync(path.join(__dirname,'../dynamic-lab/model.js'),'utf8'));
const D=DynamicPortal,{dot,norm,unit,cross,add,mul}=D;
// Independent CPU transcription of the GPU constraint projection. It changes
// only p_t; canonical spatial momenta, including the throat momentum, are kept.
function project(E,k){
 const lu=norm(E[1].slice(0,3)),lv=norm(E[2].slice(0,3)),U=unit(E[1].slice(0,3)),V=unit(E[2].slice(0,3)),N=cross(U,V),a=E.reduce((a,e,i)=>add(a,mul(e,k[i])),[0,0,0,0]);
 const au=dot(a.slice(0,3),U),av=dot(a.slice(0,3),V),an=dot(a.slice(0,3),N),tu=dot(E[0].slice(0,3),U),tv=dot(E[0].slice(0,3),V),tn=dot(E[0].slice(0,3),N),su=dot(E[3].slice(0,3),U),sv=dot(E[3].slice(0,3),V),sn=dot(E[3].slice(0,3),N),w=E[3][3],C=sn*sn+w*w,P=sn*an+w*a[3],kt=-Math.sqrt((P*P+C*(au*au+av*av))/(sn*sn+(1-tn*tn)*w*w)),ks=(P-sn*tn*kt)/C;
 return [kt,(au-tu*kt-su*ks)/lu,(av-tv*kt-sv*ks)/lv,ks];
}
let worstNull=0,worstMomentum=0,samples=0;
for(const config of [D.cfg,{...D.cfg,R:2.6,a:.15,h:.03,omega:.25,amplitude:2,frequency:.3}])
for(let pair=0;pair<4;pair++)for(let chart=1;chart<=3;chart++)for(const time of [0,4,12*Math.PI/config.omega,20*Math.PI/config.omega])for(const fraction of [-.99,-.5,0,.4,.99]){
 const z=[time,chart===3?.7:1.1,.31,fraction*Math.PI*config.h/2],G=D.geometry(pair,z,chart,config),k=[-1,.3,-.2,.15],p=G.E.map(e=>dot(e,G.E.reduce((a,e,i)=>add(a,mul(e,k[i])),[0,0,0,0]))),q=project(G.E,k),ambient=G.E.reduce((a,e,i)=>add(a,mul(e,q[i])),[0,0,0,0]),p2=G.E.map(e=>dot(e,ambient));
 const ne=Math.abs(dot(ambient,ambient)-q[0]*q[0])/Math.max(1,q[0]*q[0]);
 const pe=Math.max(...p.slice(1).map((x,i)=>Math.abs(x-p2[i+1])/Math.max(1,Math.abs(x))));
 worstNull=Math.max(worstNull,ne);worstMomentum=Math.max(worstMomentum,pe);samples++;assert(q[0]<0&&Number.isFinite(q[0]));assert(ne<1e-9&&pe<1e-9,JSON.stringify({pair,chart,z,ne,pe}));
}
console.log('PASS null-shell projection, past direction, spatial canonical momenta',{samples,worstNull,worstMomentum});
