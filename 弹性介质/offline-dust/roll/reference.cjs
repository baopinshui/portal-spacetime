// Independent check against the actual v3 proper-time metric implementation.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const root=path.resolve(__dirname,'../..'),html=fs.readFileSync(path.join(root,'proper-portal/original-v3-before-proper.html'),'utf8'),c=vm.createContext({console,Blob,TextEncoder});
for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
for(const name of ['gluing','core','geometry'])vm.runInContext(fs.readFileSync(path.join(root,'proper-portal/'+name+'.js'),'utf8'),c);
const w=.25,keys=[{tau:0,omega:[0,0,w]},{tau:8,omega:[0,0,w]}],I=[[1,0,0],[0,1,0],[0,0,1]];
const g=new c.PortalGeometry({R:2,a:.3,h:.12,mouths:[{center:[-3,0,0],basis:I,velocity:[0,0,0],clock:0},{center:[3,0,0],basis:I,velocity:[0,0,0],clock:0,motion:{mode:'loop',reference:0,keys}}]});c.ProperPortal.setup(g);
let worst=0,betaError=0,rows=[];
for(let i=0;i<101;i++){
 const s=g.L*(-.999+1.998*i/100),z=(s+g.L)/(2*g.L),f=z*z*z*(10-15*z+6*z*z),df=30*z*z*(1-z)*(1-z)/(2*g.L),x=.43*Math.cos(i),y=.43*Math.sin(1.7*i),k=[1,-w*f*y,w*f*x,-.5],M=c.ProperPortal.metric(g,{chart:1,q:[x,y,s]},.7),G=M.gamma(k),a=G.slice(1).map((v,j)=>-v+k[j+1]*G[0]);
 const expected=[w*.5*df*y-w*w*f*f*x,-w*.5*df*x-w*w*f*f*y,0];
 worst=Math.max(worst,...a.map((v,j)=>Math.abs(v-expected[j])));betaError=Math.max(betaError,Math.abs(M.beta[0]-w*f*y),Math.abs(M.beta[1]+w*f*x),Math.abs(M.N-1));rows.push({q:[x,y,s],g:M.g,a});
}
assert(worst<1e-12&&betaError<1e-12);const result={max_actual_v3_acceleration_error:worst,max_actual_v3_lapse_shift_error:betaError,points:rows.length};fs.writeFileSync(path.join(__dirname,'v3-reference.json'),JSON.stringify({result,rows}));console.log(result);
