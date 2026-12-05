'use strict';
// Read-only mathematical checks for 非惯性门性质.md; no renderer changes.
const fs=require('fs');
const {finite,leading,output}=require('./thin-scattering-estimates.cjs');
require('./core.js'); require('./thin.js');
const P=globalThis.ProperPortal,kap=2.5;
const report={convention:'physical normal preserved on transmission; common destination normal reversed',translation:[],rotation:[],critical:[],slowTranslation:[],zeroSpin:[],axis:[]};
const requireNear=(a,b,tol,label)=>{if(Math.abs(a-b)>tol)throw Error(label+': '+a+' vs '+b);};
const reflect=(w,u)=>(2*w-(1+w*w)*u)/(1+w*w-2*w*u);
let maxThinError=0,maxNormError=0,maxQuadratureError=0;
for(const [V,alpha] of [ [[.2,0],[.3,0]],[[0,.2],[0,.3]],[[.2,.2],[.3,.3]],[[.2,-.2],[.3,-.3]], [[-.2,.2],[-.3,.3]] ])for(const u of [-.6,.6]){
 const rq=Math.atanh(u)-Math.atanh(V[0]),q=Math.tanh(rq),e=-Math.sign(q),r0=rq+Math.atanh(V[1]),coeff=(-kap*alpha[0]+(Math.PI-kap)*alpha[1])/Math.abs(q),rows=[];
 for(const h of [.002,.001,.0005]){
  const r=finite({h,e,rapidity:rq,alpha:[alpha[0],-alpha[1]]});
  if(r.target!==1)throw Error('unexpected ordinary translation reflection');
  const actual=-Math.atanh(r.normal)+Math.atanh(V[1])+alpha[1]*r.tau,error=actual-r0-h*coeff;
  maxNormError=Math.max(maxNormError,Math.abs(r.norm+1));
  rows.push({h,error,errorOverH2:error/(h*h),delayOverH:r.tau/h});
 }
 report.translation.push({V,alpha,u,coefficient:coeff,rows});
}
for(const omega of [[.6,0],[0,.6],[.6,.6],[.6,-.6]])for(const b of [-.5,.5])for(const u of [-.4,.4])for(const scale of [0,.3]){
 const wi=omega[0]*b,wj=omega[1]*b,delta=Math.sign(u-wi),e=-delta,E=(1-wi*u)/Math.sqrt(1-u*u),minW2=wi*wj>=0?0:Math.min(wi*wi,wj*wj),R=E*E-1+minW2<0;
 const root=Math.sqrt(E*E-1+wj*wj),expected=R?reflect(wi,u):(wj*E+delta*root)/(E+delta*wj*root);
 const controls=[{a:[0,0,0],w:[omega[0],0,0]},{a:[0,0,0],w:[-omega[1],0,0]}],g=1/Math.sqrt(1-u*u),s=P.thinScatter(controls,0,[0,b,0],[g,0,0,g*u]);
 if(s.reflected!==R)throw Error('thin branch mismatch');
 const actual=(R?1:-1)*s.k[3]/s.k[0];requireNear(actual,expected,1e-12,'thin velocity');maxThinError=Math.max(maxThinError,Math.abs(actual-expected));
 const common=[omega[0],-omega[1]],beta=common.map(w=>w*scale),lead=leading({b,u,e,omega:common,beta}),rows=[];
 for(const h of [.002,.001,.0005]){
  const r=finite({h,b,e,rapidity:Math.atanh(u),omega:common,beta}),j=lead.target,p=h*lead.Ip,z=output(lead.E+h*lead.Ie,b*(common[j]+beta[j]*h*lead.It),e,p),psi=common[j]*h*lead.It,sgn=j?-1:1;
  const vx=sgn*(z.kn*Math.cos(psi)+p*Math.sin(psi))/z.gamma,vy=(p*Math.cos(psi)-z.kn*Math.sin(psi))/z.gamma;
  const ex=sgn*r.worldNormal-vx,ey=r.worldTransverse-vy;
  if(r.target!==lead.target)throw Error('finite branch mismatch');
  maxNormError=Math.max(maxNormError,Math.abs(r.norm+1));
  maxQuadratureError=Math.max(maxQuadratureError,Math.abs(ex),Math.abs(ey));
  let steadySecondOrderError=null;
  if(scale===0){const z2=output(E-e*kap*h*common[j]*p,common[j]*(b+h*h*lead.J),e,p),v2=sgn*(z2.kn*Math.cos(psi)+p*Math.sin(psi))/z2.gamma;steadySecondOrderError=sgn*r.worldNormal-v2;}
  rows.push({h,errorX:ex,errorY:ey,errorOverH2:[ex/(h*h),ey/(h*h)],steadySecondOrderError,norm:r.norm});
 }
 report.rotation.push({omega,b,u,scale,reflected:R,velocity:expected,rows});
}
for(const omega of [[.6,0],[.6,.6]])for(const scale of [-.3,0,.3])for(const u of [0,2*.3/(1+.3*.3)]){
 const b=.5,e=-Math.sign(u-.3),common=[omega[0],-omega[1]],beta=common.map(w=>w*scale),rows=[];
 for(const h of [.003,.001,.0003]){
  const r=finite({h,b,e,rapidity:Math.atanh(u),omega:common,beta});
  const expected=scale<0?1:0;if(r.target!==expected)throw Error('critical branch mismatch');
  maxNormError=Math.max(maxNormError,Math.abs(r.norm+1));
  rows.push({h,target:r.target,delay:r.tau,velocity:(r.target?-1:1)*r.worldNormal,norm:r.norm});
 }
 report.critical.push({omega,scale,u,rows});
}
for(const [alpha,factor] of [[[.3,0],2*kap],[[0,.3],2*kap],[[.3,.3],4*kap],[[.3,-.3],2]])for(const side of [-1,1])for(const ratio of [.7,1.3]){
 const h=1e-4,crit=Math.sqrt(factor*.3*h),q=-side*ratio*crit,r=finite({h,e:side,alpha:[alpha[0],-alpha[1]],rapidity:Math.atanh(q)}),expected=side<0&&ratio<1?0:1;
 if(r.target!==expected)throw Error('slow translation branch mismatch');
 report.slowTranslation.push({alpha,side,ratio,target:r.target});
}
const K=120*(12-Math.PI*Math.PI)/Math.PI**5;
for(const beta of [[.2,0],[0,.2],[.2,.2],[.2,-.2]])for(const u of [-.4,.4]){
 const b=.5,v=Math.abs(u),e=-Math.sign(u),rows=[];
 for(const h of [.002,.001,.0005]){
  const r=finite({h,b,e,rapidity:Math.atanh(u),omega:[0,0],beta:[beta[0],-beta[1]]}),vx=u+h*b*(1-v*v)/v*(Math.PI*beta[1]-K*(beta[0]+beta[1])),vy=e*h*h/v*(beta[0]*(1-Math.PI*K/2)+beta[1]*(-1-Math.PI*K/2+Math.PI*Math.PI/2));
  if(r.target!==1)throw Error('zero-spin ordinary branch mismatch');
  rows.push({h,errorX:-r.worldNormal-vx,errorY:r.worldTransverse-vy,errorYOverH3:(r.worldTransverse-vy)/h**3});
 }report.zeroSpin.push({beta,u,rows});
}
for(const omega of [[.6,0],[0,.6],[.6,.6],[.6,-.6]])for(const u of [-.4,.4]){
 const rows=[];for(const h of [.002,.001,.0005]){
  const r=finite({h,b:0,e:-Math.sign(u),rapidity:Math.atanh(u),omega:[omega[0],-omega[1]]}),prediction=h*Math.sign(u)*(K*(omega[0]+omega[1])-Math.PI*omega[1]);
  if(r.target!==1)throw Error('axis ordinary branch mismatch');
  rows.push({h,error:r.worldTransverse-prediction});
 }report.axis.push({omega,u,rows});
}
report.summary={translationCases:report.translation.length,rotationCases:report.rotation.length,criticalCases:report.critical.length,slowTranslationCases:report.slowTranslation.length,zeroSpinCases:report.zeroSpin.length,axisCases:report.axis.length,maxThinError,maxNormError,maxQuadratureError};
fs.writeFileSync('proper-portal/properties-orientation-verification.json',JSON.stringify(report,null,2));
console.log(JSON.stringify(report.summary,null,2));
