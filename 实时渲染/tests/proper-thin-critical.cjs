const fs=require('fs'),path=require('path'),assert=require('assert'),{c,P}=require('./proper-runtime.cjs')();
const I=[[1,0,0],[0,1,0],[0,0,1]],V=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],Z={a:[0,0,0],w:[0,0,0]},report={sweep:[],rim:[]};
const saved=JSON.parse(fs.readFileSync(path.join(__dirname,'../proper-portal/swept-rest-repro.json'),'utf8'));
{const g=new c.PortalGeometry({...saved.params,mouths:saved.mouths});P.setup(g);const x=saved.camera,cam=new c.PortalCamera(g,x.state);cam.mode='free';cam.coordinateTime=x.coordinateTime-.1;cam.U=x.U.slice();cam.E=x.E.map(v=>v.slice());
 for(let n=0;n<30&&!cam.frozen;n++)cam.update(.01,{thrust:[0,0,0]});
 assert(cam.frozen&&/渐近滞留/.test(cam.lastError));report.sweep.push({source:'zero-thickness swept rest',diagnostic:cam.lastError});}

for(const x of [.001,.01,.2251337581869717,1]){
 const C=[{a:[0,0,0],w:[0,.16,0]},Z],K=[1,0,0,0],y=[x,.3,0],S=P.thinScatter(C,0,y,K,{branch:'reflect'}),T=P.thinTransport(S,V),b=.16*x;
 assert(Math.abs(S.k[0]-(1+b*b)/(1-b*b))<1e-13);assert(Math.abs(S.k[3]+2*b/(1-b*b))<1e-13);
 assert(P.norm(P.sub(T[0],S.k))<1e-12);for(let j=0;j<4;j++)for(let l=0;l<4;l++)assert(Math.abs(P.md(T[j],T[l])-(j===l?(j===0?-1:1):0))<1e-12);
 const reverse=P.thinScatter(C,0,y,P.mul(S.k,-1),{branch:'reflect'}),back=P.thinTransport(reverse,T);for(let j=0;j<4;j++)assert(P.norm(P.sub(back[j],V[j]))<1e-11);
 report.sweep.push({x,velocity:S.k[3]/S.k[0],frameError:Math.abs(P.md(T[0],T[0])+1)});
}
for(const velocity of [[-1,0,0],[-.6,0,-.8],[.6,0,-.8],[-.6,.2,-.8]]){
 const K=[Math.hypot(...velocity),...velocity],mouths=[{center:[-10,0,0],basis:I},{center:[10,4,0],basis:I}],C=[Z,Z],S=P.thinRimScatter(C,[2,0,0],K,V,0),rows=[];
 for(const h of [.003,.001,.0003]){
  const g=new c.PortalGeometry({R:2,a:Math.PI*h/2,h,mouths});P.setup(g);const start=P.sub([-8,0,0],P.mul(velocity,.2)),r=g.advance4({chart:0,q:start},0,K,.4,V);assert(r.ok,r.reason);assert(r.transitions>=2);
  const expected=g.worldFour(1,g.gluingFour(1,S.k)),error=P.norm(P.sub(r.k,expected));rows.push({h,error});
 }
 assert(rows.at(-1).error<.005,JSON.stringify({velocity,rows}));report.rim.push({velocity,rows,iterations:S.iterations});
 const g=new c.PortalGeometry({R:2,a:0,h:0,mouths});P.setup(g);const r=g.advance4({chart:0,q:P.sub([-8,0,0],P.mul(velocity,.2))},0,K,.4,V);assert(r.ok,r.reason);assert(r.transitions>=2);assert(P.norm(P.sub(r.k,g.worldFour(1,g.gluingFour(1,S.k))))<1e-8);
}
{
 const mouths=[{center:[-10,0,0],basis:I},{center:[10,4,0],basis:I,motion:{reference:0,keys:[{tau:-10},{tau:-5,a:[-.2,0,0]},{tau:5,a:[-.2,0,0]},{tau:10}]}}],g=new c.PortalGeometry({R:2,a:0,h:0,mouths});P.setup(g);
 const K=[1,5/6,0,-Math.sqrt(11)/6],hit={i:0,localTime:0,p:[1,0,0],face:1},S=P.resolveThinCritical(g,hit,K,P.data(g,0,0),hit.p,{kind:'exit-tangent',root:1}),T=P.thinTransport(S,V);
 assert(S.reflected);assert(P.norm(P.sub(S.k,[1,5/6,0,Math.sqrt(11)/6]))<1e-12);for(let i=0;i<4;i++)for(let j=0;j<4;j++)assert(Math.abs(P.md(T[i],T[j])-(i===j?(i===0?-1:1):0))<1e-10);
 report.criticalReflection={k:S.k,references:S.references};
}
{
 const C=[Z,{a:[.01,.02,0],w:[.03,.04,.02]}],K=[1,-.6,.2,-Math.sqrt(.6)],S=P.thinRimScatter(C,[2,0,0],K,V,0),rows=[];
 for(const h of [.003,.001,.0003]){
  const mouths=C.map((ctrl,i)=>({center:[i?10:-10,i?5:0,0],basis:I,motion:{reference:0,keys:[{tau:-10},{tau:-5,a:ctrl.a,omega:ctrl.w},{tau:5,a:ctrl.a,omega:ctrl.w},{tau:10}]}}));
  const g=new c.PortalGeometry({R:2,a:Math.PI*h/2,h,mouths});P.setup(g);const actual=P.data(g,0,0),expected=P.thinRimScatter(actual,[2,0,0],K,V,0),pos=P.sub([-8,0,0],P.mul(K.slice(1),.1)),r=g.advance4({chart:0,q:pos},-.1,K,.3,V);assert(r.ok,r.reason);assert(r.transitions>=2);
  const exit=2*0+expected.target,error=P.norm(P.sub(r.k,g.worldFour(exit,g.gluingFour(exit,expected.k),0)));rows.push({h,error});
 }
 assert(rows.at(-1).error<rows[0].error*.2);report.dynamicRim=rows;
}
{
 const mouths=[0,1].map(i=>({center:[i?10:-10,0,0],basis:I,motion:{mode:'loop',keys:[{tau:0,omega:[0,i?-.16:.16,0]},{tau:2*Math.PI/.16,omega:[0,i?-.16:.16,0]}]}})),g=new c.PortalGeometry({R:2,a:0,h:0,mouths});P.setup(g);
 const hit={i:0,p:[.5,.2,0],localTime:0,face:-1},K=[1,0,0,0];assert.throws(()=>P.resolveThinCritical(g,hit,K,P.data(g,0,0),hit.p,{kind:'interior-double-root',root:.5}),e=>e.thinTrapped===true);report.internalDoubleRoot={trapped:true};
}
{
 const b=.8/Math.sqrt(.48)-1,mouths=[{center:[-10,0,0],basis:I},{center:[10,4,0],basis:I,motion:{reference:0,keys:[{tau:-10},{tau:-5,a:[-b,0,0]},{tau:5,a:[-b,0,0]},{tau:10}]}}],g=new c.PortalGeometry({R:2,a:0,h:0,mouths});P.setup(g);
 const K=[.8,Math.sqrt(1.48),0,-.4],hit={i:0,localTime:0,p:[1,0,0],face:1},S=P.resolveThinCritical(g,hit,K,P.data(g,0,0),hit.p,{kind:'exit-tangent',root:1}),T=P.thinTransport(S,V);
 assert(S.reflected);assert(P.norm(P.sub(S.k,[.8,Math.sqrt(1.48),0,.4]))<1e-12);assert(Math.abs(P.md(S.k,S.k)-1)<1e-13);for(let i=0;i<4;i++)for(let j=0;j<4;j++)assert(Math.abs(P.md(T[i],T[j])-(i===j?(i===0?-1:1):0))<1e-10);
 const r=g.advance4({chart:0,q:P.sub([-9,0,0],P.mul(K.slice(1),.2))},-.2*K[0],K,1,V);assert(r.ok,r.reason);assert.equal(r.transitions,1);assert(r.state.thinContact===undefined);report.spacelikeCriticalReflection={k:S.k,references:S.references};
}
report.rimCausalClasses=[];
{
 const mouths=[{center:[-10,0,0],basis:I,motion:{mode:'loop',keys:[{tau:0,omega:[0,.16,0]},{tau:2*Math.PI/.16,omega:[0,.16,0]}]}},{center:[10,4,0],basis:I}],g=new c.PortalGeometry({R:2,a:0,h:0,mouths});P.setup(g);
 const rows=[];for(const h of [.001,.0001,.00001]){const fg=new c.PortalGeometry({R:2,a:Math.PI*h/2,h,mouths});P.setup(fg);const r=fg.advance4({chart:0,q:[-10+.2251337581869717,.3,0]},-.3,[1,0,0,0],.8);assert(r.ok,r.reason);assert.equal(r.transitions,1);assert([1,2].includes(r.state.chart));assert(P.norm(r.k.slice(1))<1e-9);rows.push({h,normalizedDistance:(fg.L-r.state.q[2])/h,iterations:r.iterations});}assert(rows.at(-1).normalizedDistance<rows[0].normalizedDistance);report.sweptFiniteTrapping=rows;
}
report.doubleRootCausalClasses=[];
for(const px of [1,1.4]){
 const mouths=[0,1].map(i=>({center:[i?10:-10,0,0],basis:I,motion:{mode:'loop',keys:[{tau:0,omega:[0,i?-.16:.16,0]},{tau:2*Math.PI/.16,omega:[0,i?-.16:.16,0]}]}})),g=new c.PortalGeometry({R:2,a:0,h:0,mouths});P.setup(g);
 const hit={i:0,p:[.5,.2,0],localTime:0,face:-1},K=[1,px,0,0],S=P.resolveThinCritical(g,hit,K,P.data(g,0,0),hit.p,{kind:'interior-double-root',root:.5});assert(!S.reflected);assert(S.references.length>=3&&S.references.every(r=>!r.reflected));assert(Math.abs(P.md(S.k,S.k)-P.md(K,K))<1e-13);const T=P.thinTransport(S,V);assert(P.norm(P.sub(P.add(T[0],P.mul(T[1],px)),S.k))<1e-12);report.doubleRootCausalClasses.push({kappa:P.md(K,K),k:S.k,references:S.references});
}
for(const K of [[1.4,-.6,.2,-.8],[0,-.6,.2,-.8]]){
 const mouths=[{center:[-10,0,0],basis:I},{center:[10,4,0],basis:I}],S=P.thinRimScatter([Z,Z],[2,0,0],K,V,0),g=new c.PortalGeometry({R:2,a:0,h:0,mouths});P.setup(g);
 const r=g.advance4({chart:0,q:P.sub([-8,0,0],P.mul(K.slice(1),.2))},-.2*K[0],K,.4,V);assert(r.ok,r.reason);assert.equal(r.transitions,2);assert(Math.abs(P.md(S.k,S.k)-P.md(K,K))<1e-8);
 const errors=[];for(const h of [.001,.0003]){const f=new c.PortalGeometry({R:2,a:Math.PI*h/2,h,mouths});P.setup(f);const r=f.advance4({chart:0,q:P.sub([-8,0,0],P.mul(K.slice(1),.2))},-.2*K[0],K,.4,V);assert(r.ok,r.reason);const error=P.norm(P.sub(r.k,f.worldFour(1,f.gluingFour(1,S.k))));errors.push({h,error});}assert(errors[1].error<errors[0].error*.4);report.rimCausalClasses.push({kappa:P.md(K,K),out:S.k,errors});
}
console.log(JSON.stringify(report,null,2));fs.writeFileSync(path.join(__dirname,'artifacts/common-flat-critical.json'),JSON.stringify(report,null,2));
