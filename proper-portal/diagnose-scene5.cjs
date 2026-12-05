'use strict';
const fs=require('fs'),path=require('path'),vm=require('vm');
const scene=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (5).json','utf8'));
const c=vm.createContext({console,Blob,TextEncoder}),html=fs.readFileSync('proper-portal/original-v3-before-proper.html','utf8');
for(const m of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],c);
for(const n of ['core','geometry','thin','thin-critical','thin-rim'])vm.runInContext(fs.readFileSync('proper-portal/'+n+'.js','utf8'),c);
const P=c.ProperPortal,g=new c.PortalGeometry({...scene.params,mouths:scene.mouths});P.setup(g);
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),add=(a,b,t=1)=>a.map((v,i)=>v+t*b[i]),sub=(a,b)=>add(a,b,-1),mag=a=>Math.hypot(...a);
function cameraRay(sx,sy,aspect=994/1912){const t=Math.tan(scene.settings.fov*Math.PI/360),n=[(2*sx-1)*t,(1-2*sy)*aspect*t,1],l=mag(n);return scene.camera.U.map((v,j)=>-v+n.reduce((s,x,i)=>s+x/l*scene.camera.E[i][j],0));}
function hitMouth(x,time,K,max=300){let hit=null;for(let i=0;i<scene.mouths.length;i++){
 const m=scene.mouths[i],N=m.basis[2],p=sub(x,m.center),den=dot(N,K.slice(1));if(Math.abs(den)<1e-14)continue;
 const t=-dot(p,N)/den;if(!(t>1e-8&&t<max))continue;const q=add(x,K.slice(1),t);if(mag(sub(q,m.center))>scene.params.R)continue;
 const e=g.localEvent(i,time+K[0]*t,q);e.q[2]=0;hit={t,p:e.q,i,localTime:e.time,face:-Math.sign(den),rim:false};max=t;
 }return hit;}
function hitObject(x,K){let best={t:300,object:'sky',point:null};for(const o of scene.objects){if(o.chart!==0||mag(o.velocity)>0||o.type==='arrow')continue;const k=K.slice(1),d=sub(x,o.position);let t=Infinity;
 if(o.type==='plane')t=-d[1]/k[1];
 else if(o.type==='sphere'){const A=dot(k,k),B=dot(d,k),C=dot(d,d)-o.size[0]**2,D=B*B-A*C;if(D>=0){t=(-B-Math.sqrt(D))/A;if(t<1e-8)t=(-B+Math.sqrt(D))/A;}}
 else if(o.type==='box'||o.type==='clock'){let lo=-Infinity,hi=Infinity;for(let j=0;j<3;j++){if(Math.abs(k[j])<1e-15){if(Math.abs(d[j])>o.size[j])hi=-Infinity;continue;}const a=(-o.size[j]-d[j])/k[j],b=(o.size[j]-d[j])/k[j];lo=Math.max(lo,Math.min(a,b));hi=Math.min(hi,Math.max(a,b));}if(hi>=lo)t=lo>1e-8?lo:hi;}
 if(t>1e-8&&t<best.t)best={t,object:o.id,point:add(x,k,t)};
 }return best;}
function one(hit,K){const y=g.gluingVector(hit.i,hit.p,true),local=g.gluingFour(hit.i,g.localFour(hit.i,K,hit.localTime),true),C=P.data(g,hit.i>>1,hit.localTime),i=hit.i%2,j=1-i,J=y[0]*local[2]-y[1]*local[1],outEnergy=local[0]+(C[j].w[2]-C[i].w[2])*J,D=outEnergy**2-local[1]**2-local[2]**2,S=P.thinScatter(C,i,y,local),expected=local.slice();
 expected[0]=D<0?local[0]:outEnergy;expected[3]=-Math.sign(local[3])*Math.sqrt(D<0?local[3]**2:Math.max(0,D));
 const error=mag(sub(expected,S.k));if(error>1e-8||(D<0)!==S.reflected)throw Error('analytic mismatch '+JSON.stringify({D,S,error}));
 const out=P.crossThin(g,hit,K,[]);
 return {out,info:{entry:hit.i,exit:2*(hit.i>>1)+S.target,reflected:S.reflected,radius:Math.hypot(y[0],y[1]),J,D,inputNormal:local[3],outputNormal:S.k[3],energyFactor:Math.abs(outEnergy/local[0]),error,localK:local,point:hit.p,time:hit.localTime}};
}
function trace(sx,sy,aspect){let K=cameraRay(sx,sy,aspect),x=scene.camera.state.q.slice(),time=scene.camera.coordinateTime;const events=[];
 for(let i=0;i<16;i++){const obj=hitObject(x,K),h=hitMouth(x,time,K,obj.t);if(!h)return {sx,sy,events,object:obj.object,point:obj.point,K};const r=one(h,K);events.push(r.info);x=r.out.state.q;time=r.out.time;K=r.out.k;}
 return {sx,sy,events,object:'budget'};
}
const rows=[],counts={};let maxError=0;const W=258,H=180,pixels=Buffer.alloc(W*H*3),aspect=904/1292;
for(let y=0;y<H;y++)for(let x=0;x<W;x++){
 const sx=(x+.5)/W,sy=(y+.5)/H,K=cameraRay(sx,sy,aspect),hit=hitMouth(scene.camera.state.q,scene.camera.coordinateTime,K),off=3*(x+W*y);let rgb=[36,42,50];
 if(hit){const r=one(hit,K).info;maxError=Math.max(maxError,r.error);const name=hit.i+(r.reflected?'R':'T');counts[name]=(counts[name]||0)+1;if(hit.i===0){rgb=r.reflected?[226,85,65]:r.D<.04?[255,215,65]:[50,161,205];}else rgb=[110,110,125];}
 pixels.set(rgb,off);
}
fs.writeFileSync('proper-portal/scene5-branches.ppm',Buffer.concat([Buffer.from(`P6\n${W} ${H}\n255\n`),pixels]));
if(process.argv.includes('--render')){
 const image=Buffer.alloc(W*H*3);for(let y=0;y<H;y++)for(let x=0;x<W;x++){
  const r=trace((x+.5)/W,(y+.5)/H,aspect),o=scene.objects.find(o=>o.id===r.object);let color=[.1,.15,.2];
  if(o){color=o.color.slice();const p=sub(r.point,o.position);if(o.type==='plane'){color=p[0]>=0?(p[2]>=0?[.90,.15,.09]:[.46,.10,.86]):(p[2]>=0?[.60,.82,.04]:[.02,.57,.76]);const check=((Math.floor(p[0]/o.size[0])+Math.floor(p[2]/o.size[0]))%2+2)%2;color=color.map(v=>v*(check?.65:.3));}
   else if(o.type==='box'||o.type==='clock'){let axis=0;for(let j=1;j<3;j++)if(Math.abs(Math.abs(p[j])-o.size[j])<Math.abs(Math.abs(p[axis])-o.size[axis]))axis=j;const cell=Math.min(.5,.5*o.size.slice().sort((a,b)=>a-b)[1]),q=p.filter((_,j)=>j!==axis),check=((Math.floor(q[0]/cell)+Math.floor(q[1]/cell))%2+2)%2;color=color.map(v=>v*(check?1:.3));}
  }image.set(color.map(v=>Math.min(255,Math.round(255*Math.sqrt(Math.max(0,v))))),3*(x+W*y));
 }fs.writeFileSync('proper-portal/scene5-cpu.ppm',Buffer.concat([Buffer.from(`P6\n${W} ${H}\n255\n`),image]));
}
for(const ar of [aspect,994/1912])for(const sx of [.35,.45,.55,.65,.75])for(const sy of [.55,.65,.75,.85])rows.push({...trace(sx,sy,ar),aspect:ar});
const report={scene:scene.version,omega:.16,counts,maxError,rows};
fs.writeFileSync('proper-portal/scene5-diagnosis.json',JSON.stringify(report,null,2));
console.log(JSON.stringify({counts,maxError,samples:rows.filter(r=>r.aspect===aspect&&r.sx===.55).map(r=>({sy:r.sy,path:r.events.map(e=>({entry:e.entry,R:e.reflected,D:e.D,J:e.J,energy:e.energyFactor})),object:r.object,point:r.point}))},null,2));
if(process.argv.includes('--finite')){
 const probes=[];
 for(const [sx,sy] of [[.35,.55],[.45,.55],[.55,.535],[.55,.55],[.55,.65]]){const K=cameraRay(sx,sy,aspect),hit=hitMouth(scene.camera.state.q,scene.camera.coordinateTime,K);if(!hit||hit.i!==0)continue;const exact=one(hit,K);
  for(const h of [.002,.0006,.0002]){const r=P.thinReference(g,hit,exact.info.localK,h);if(r.reflected!==exact.info.reflected)throw Error('finite branch mismatch');probes.push({sx,sy,h,expectedReflection:exact.info.reflected,reflection:r.reflected,error:mag(sub(r.k,exact.out.k)),delay:r.delay,iterations:r.iterations});}
 }
 report.finite=probes;fs.writeFileSync('proper-portal/scene5-diagnosis.json',JSON.stringify(report,null,2));console.log(JSON.stringify({finite:probes},null,2));
}
