'use strict';
// Independent planar Hamilton integration and thin-layer quadratures.
// This is a mathematical verification tool; it does not edit the renderer.
const fs=require('fs'),H=Math.PI/2,ratio=2.5;
const blend=x=>x*x*x*(10+x*(-15+6*x));
const derivative=x=>30*x*x*(1-x)*(1-x);
const mix=(a,b,f)=>a+(b-a)*f;
function rk(fun,y,step){
 const a=fun(y),b=fun(y.map((x,i)=>x+step*a[i]/2)),c=fun(y.map((x,i)=>x+step*b[i]/2)),d=fun(y.map((x,i)=>x+step*c[i]));
 return y.map((x,i)=>x+step*(a[i]+2*b[i]+2*c[i]+d[i])/6);
}
function finite({h,b=0,e,omega=[0,0],beta=[0,0],alpha=[0,0],rapidity}){
 const gamma=Math.cosh(rapidity),kn=Math.sinh(rapidity),wi=omega[0]*b,L=1+e*ratio*h*alpha[0];
 // State: tau/h, transverse position, s/h, p_tau, p_b, p_s.
 let Y=[0,b,-H,-L*gamma+wi*kn,0,-e*kn],step=.005,count=0;
 const flow=Y=>{
  const [t,b,s,pt,pb,ps]=Y,x=Math.max(0,Math.min(1,(s+H)/Math.PI)),f=blend(x),df=derivative(x)/Math.PI,S=Math.sin(s),C=Math.cos(s),F=ratio-C;
  const aa=mix(...alpha,f),ai=e*(aa*S+F*df*(alpha[1]-alpha[0])),ww=omega.map((w,i)=>w+beta[i]*h*t),w=mix(...ww,f),wd=mix(...beta,f),dw=ww[1]-ww[0],L=1+e*h*F*aa,Wb=-e*h*F*w,Wn=b*w,N2=L*L-Wn*Wn*C*C;
  const kt=(Wb*pb+e*S*Wn*ps-pt)/N2,kb=pb-Wb*kt,ks=ps-e*S*Wn*kt,Z=e*S*ks+Wn*kt;
  return [kt,h*kb,ks,h*kt*wd*(-e*h*F*pb+b*Z),h*w*kt*Z,
   h*kt*pb*(-e*w*S-e*F*df*dw)+kt*Z*b*df*dw-h*L*ai*kt*kt+kt*Wn*e*C*ks];
 };
 for(;count<150000;count++){
  const one=rk(flow,Y,step),half=rk(flow,Y,step/2),two=rk(flow,half,step/2),err=Math.max(...two.map((v,i)=>Math.abs(v-one[i])/(1+Math.abs(v))))/15;
  if(err>2e-11){step*=Math.max(.15,.85*Math.pow(2e-11/err,.2));continue;}
  if(two[2]>H||two[2]<-H){
   const end=two[2]>H?H:-H;let lo=0,hi=step;
   for(let j=0;j<45;j++){const m=(lo+hi)/2,z=rk(flow,rk(flow,Y,m/2),m/2);if(end>0?z[2]<end:z[2]>end)lo=m;else hi=m;}
   Y=rk(flow,rk(flow,Y,hi/2),hi/2);Y[2]=end;break;
  }
  Y=two;step=Math.min(.2,step*Math.max(.3,Math.min(2,.85*Math.pow(2e-11/Math.max(err,1e-30),.2))));
 }
 if(count>=150000)throw Error('integration budget exhausted');
 const target=Y[2]>0?1:0,[t,bo,s,pt,pb,ps]=Y,tau=h*t,S=Math.sin(s),w=omega[target]+beta[target]*tau,Lout=1+e*ratio*h*alpha[target],Wb=-e*ratio*h*w,Wn=bo*w;
 const kt=(Wb*pb+e*S*Wn*ps-pt)/(Lout*Lout),ks=ps-e*S*Wn*kt,K=[Lout*kt,pb,e*S*ks+Wn*kt],phase=omega[target]*tau+beta[target]*tau*tau/2;
 return {target,tau,b:bo,p:pb,E:-pt,K,normal:K[2]/K[0],transverse:K[1]/K[0],worldNormal:(K[2]*Math.cos(phase)+K[1]*Math.sin(phase))/K[0],worldTransverse:(K[1]*Math.cos(phase)-K[2]*Math.sin(phase))/K[0],norm:-K[0]*K[0]+K[1]*K[1]+K[2]*K[2],iterations:count};
}
function leading({b,u,e,omega,beta=[0,0]},panels=65536){
 const gamma=1/Math.sqrt(1-u*u),w0=b*omega[0],w1=b*omega[1],E=gamma*(1-w0*u),minW=w0*w1<=0?0:Math.min(Math.abs(w0),Math.abs(w1)),reflect=E*E-1+minW*minW<0;
 let stop=H;
 if(reflect){const wr=Math.sign(w0)*Math.sqrt(1-E*E),fr=(wr-w0)/(w1-w0);let lo=0,hi=1;for(let i=0;i<60;i++){const m=(lo+hi)/2;if(blend(m)<fr)lo=m;else hi=m;}stop=Math.PI*(lo+hi)/2-H;}
 let It=0,Ip=0,Ie=0,J=0;
 const length=reflect?Math.PI:1,dx=length/panels;
 for(let j=0;j<panels;j++){
  const x=(j+.5)*dx,s=reflect?-H+(stop+H)*Math.sin(x)**2:-H+Math.PI*x,dsdx=reflect?2*(stop+H)*Math.sin(x)*Math.cos(x):Math.PI,dir=reflect&&x>H?-1:1;
  const f=blend((s+H)/Math.PI),S=Math.sin(s),C=Math.cos(s),F=ratio-C,o=mix(...omega,f),bet=mix(...beta,f),w=b*o,N=Math.sqrt(1-w*w*C*C),D=E*E-1+w*w,k=dir*Math.sqrt(Math.max(D,1e-30))/N,T=(E+e*w*S*k)/(1-w*w),Z=w*T+e*S*k,measure=dsdx*dx/k;
  const dp=o*T*Z*measure;
  J+=(Ip+dp/2+e*F*o*T)*measure;Ip+=dp;It+=T*measure;Ie-=b*bet*T*Z*measure;
 }
 return {E,It,Ip,Ie,J,target:reflect?0:1};
}
function output(E,w,e,p=0){const D=E*E-(1-w*w)*(1+p*p),root=Math.sqrt(D),gamma=(E+e*w*root)/(1-w*w),kn=(w*E+e*root)/(1-w*w);return {gamma,kn,u:kn/gamma};}
if(require.main===module){
 const report={translation:[],rotation:[],critical:[]};
 for(const [V,a] of [[[.2,0],[.3,0]],[[0,.2],[0,.3]],[[.2,.2],[.3,.3]],[[.2,-.2],[.3,-.3]]]){
  const u=.6,q=Math.atanh(u)-Math.atanh(V[0]),e=-Math.sign(q),p=Math.sinh(Math.abs(q)),g=Math.cosh(q),r0=Math.atanh(V[1])-q,coefficient=g/p*(ratio*a[0]+(Math.PI-ratio)*a[1]);
  const rows=[];for(const h of [.002,.001,.0005]){const r=finite({h,e,alpha:a,rapidity:q}),actual=Math.atanh(r.normal)+Math.atanh(V[r.target])+a[r.target]*r.tau,approx=r0+h*coefficient;rows.push({h,target:r.target,error:actual-approx,errorOverH2:(actual-approx)/(h*h),delayOverH:r.tau/h});}
  report.translation.push({V,a,coefficient,rows});
 }
 for(const omega of [[.6,0],[0,.6],[.6,.6],[.6,-.6]])for(const scale of [0,.3])for(const u of [-.4,.4]){
  const b=.5,e=-Math.sign(u-b*omega[0]),beta=omega.map(w=>w*scale),lead=leading({b,u,e,omega,beta}),rows=[];
  for(const h of [.002,.001,.0005]){
   const r=finite({h,b,e,omega,beta,rapidity:Math.atanh(u)}),j=lead.target,pred=output(lead.E+h*lead.Ie,b*(omega[j]+beta[j]*h*lead.It),e),vY=h*(lead.Ip/pred.gamma-omega[j]*lead.It*pred.u);
   let order2=null;if(scale===0){const bo=b+h*h*lead.J,p=h*lead.Ip,E=lead.E-e*ratio*h*omega[j]*p,z=output(E,omega[j]*bo,e,p),angle=omega[j]*h*lead.It;order2=(z.kn*Math.cos(angle)+p*Math.sin(angle))/z.gamma;}
   rows.push({h,target:r.target,errorX:r.worldNormal-pred.u,errorY:r.worldTransverse-vY,errorX2:order2===null?null:r.worldNormal-order2,delayError:r.tau-h*lead.It,positionError:r.b-b-h*h*lead.J,norm:r.norm});
  }report.rotation.push({omega,beta,u,lead,rows});
 }
 for(const omega of [[.6,0],[.6,-.6]])for(const scale of [-.3,0,.3])for(const u of [0,2*.3/(1+.3*.3)]){
  const b=.5,e=-Math.sign(u-b*omega[0]),beta=omega.map(w=>w*scale),rows=[];
  for(const h of [.003,.001,.0003]){const r=finite({h,b,e,omega,beta,rapidity:Math.atanh(u)});rows.push({h,target:r.target,tau:r.tau,normal:r.worldNormal,p:r.p,energyChange:r.E-1,norm:r.norm});}
  report.critical.push({omega,beta,u,rows});
 }
 fs.writeFileSync('proper-portal/thin-scattering-estimates-results.json',JSON.stringify(report,null,2));
 console.log(JSON.stringify(report,null,2));
}
module.exports={finite,leading,output};
