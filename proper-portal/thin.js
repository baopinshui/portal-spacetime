/* Fixed-exterior-data limit a/h=pi/2. No epsilon denominators in transport.
 * Critical branch selection is separate from the finite endpoint momentum. */
(function(root){'use strict';
const P=root.ProperPortal,{add,sub,mul,dot,norm,md,cross}=P,H=Math.PI/2;
const mix=(a,b,f)=>add(mul(a,1-f),mul(b,f));
const smooth=x=>x<=.5?x*x*x*(10+x*(-15+6*x)):1-smooth(1-x);
const tail=x=>(1-x)*(1-x)*(1-x)*(10+(1-x)*(-15+6*(1-x)));
const smoothD=x=>30*x*x*(1-x)*(1-x);
function scatterDeveloped(controls,side,y,K,options={}){
 const at=f=>{const a=mix(controls[0].a,controls[1].a,f),w=mix(controls[0].w,controls[1].w,f);return {L:1+dot(a,y),W:cross(w,y)};};
 const ends=[at(0),at(1)],incoming=ends[side],p=[K[1],K[2]],kappa=md(K,K),pt=-incoming.L*K[0]+dot(incoming.W,K.slice(1)),m2=K[0]*K[0]-K[3]*K[3],rel=K[3]-incoming.W[2]*K[0]/incoming.L;
 // Retain acceleration differences even when both 1+a.y round to one.
 const Q=f=>pt-dot(at(f).W.slice(0,2),p),dL=dot(sub(controls[1].a,controls[0].a),y),dW=cross(sub(controls[1].w,controls[0].w),y),dQ=-dot(dW.slice(0,2),p),A=dQ*dQ-m2*(dL*dL-dW[2]*dW[2]);
 const qin=Q(side),Cprime=2*(incoming.L*dL-incoming.W[2]*dW[2]),entry=(incoming.L*K[3]-incoming.W[2]*K[0])**2,Bentry=2*qin*dQ-m2*Cprime;
 const B=Bentry-2*A*side,C=entry-B*side-A*side*side,raw=f=>f===side?entry:entry+(f-side)*(Bentry+A*(f-side));
 const scale=Math.max(entry,Math.abs(A),Math.abs(B),Math.abs(C),Number.MIN_VALUE),tol=32*Number.EPSILON*scale;
 const d0=raw(0),d1=raw(1),vertex=A>0?Math.max(0,Math.min(1,-B/(2*A))):0,min=Math.min(d0,d1,raw(vertex));
 let critical=null,rootAt=null;
 if(Math.abs(rel)<=8*Number.EPSILON*Math.max(1,norm(K)))critical='entrance-tangent';
 if(Math.abs(min)<=tol){rootAt=Math.abs(d0)<=tol?0:Math.abs(d1)<=tol?1:vertex;critical=rootAt===side?'entrance-tangent':rootAt===1-side?'exit-tangent':'interior-double-root';}
 let reflected=min < -tol;
 if(critical){if(options.branch==='reflect')reflected=true;else if(options.branch==='transmit')reflected=false;else{const error=new Error('零厚度门：'+critical+' 需要有限厚度分支选择');error.thinCritical={kind:critical,root:rootAt};throw error;}}
 let zero=rootAt;
 if(reflected&&zero===null){const disc=B*B-4*A*C;if(A===0)zero=-C/B;else{const q=-.5*(B+Math.sign(B||1)*Math.sqrt(Math.max(0,disc))),roots=[q/A,C/q].filter(f=>f>=0&&f<=1);zero=roots.sort((a,b)=>side?b-a:a-b)[0];}}
 const disc=f=>zero===null?raw(f):(f-zero)*(A*(f+zero)+B);
 function values(x){const f=x<=.5?smooth(x):1-tail(x),j=zero===1?-tail(x):zero===0?smooth(x):f-zero;return {f,D:zero===null?raw(f):j*(A*(j+2*zero)+B)};}
 const target=reflected?side:1-side,out=ends[target],q=Q(target),c=out.L*out.L-out.W[2]*out.W[2],sgn=(reflected?-1:1)*Math.sign(rel||options.direction||1),D=Math.sqrt(Math.max(0,disc(target)));
 const next=[(-out.L*q+sgn*out.W[2]*D)/c,p[0],p[1],(-out.W[2]*q+sgn*out.L*D)/c];
 let turn=null;if(reflected){let lo=0,hi=1;for(let j=0;j<55;j++){const x=(lo+hi)/2;if(smooth(x)<zero)lo=x;else hi=x;}turn=zero===0?-H:zero===1?H:((lo+hi)/2)*Math.PI-H;}
 return {k:next,inputK:K.slice(),reflected,target,pt,p,kappa,m2,rel,disc,values,at,turn,controls,y,side,critical,zero,coeff:[C,B,A],ends};
}
function transportDeveloped(S,vectors){
 if(!vectors.length)return [];
 // A 1+1 dimensional connection is a Lorentz boost. Determine that boost
 // algebraically from the transported tangent, including chart orientation.
 // This removes every endpoint 0/0 in the normal-motion subfamily.
 if(S.ends.every(e=>e.W[0]===0&&e.W[1]===0)){
  const orientation=1,ki=S.inputK,ko=S.k;
  // Use a nonzero light-cone component. Dividing by m2 would create 0/0
  // for normal null vectors and lose precision close to that limit.
  if(ki&&Math.abs(ki[0])+Math.abs(ki[3])>0){const sign=ki[0]*orientation*ki[3]>=0?1:-1,r=(ko[0]+sign*ko[3])/(ki[0]+sign*orientation*ki[3]),ch=(r+1/r)/2,sh=sign*(r-1/r)/2;
   return vectors.map(v=>[ch*v[0]+sh*orientation*v[3],v[1],v[2],sh*v[0]+ch*orientation*v[3]]);
  }
 }
 const kap=S.side?1:-1,face=-kap*Math.sign(S.rel),initial=S.at(S.side),input=vectors.map(V=>{const t=V[0]/initial.L;return [t,V[1]-initial.W[0]*t,V[2]-initial.W[1]*t,face*(V[3]-initial.W[2]*t)];});
 const legs=S.reflected?[[kap*H,S.turn,-kap],[S.turn,kap*H,kap]]:[[kap*H,-kap*H,-kap]],dL=dot(sub(S.controls[1].a,S.controls[0].a),S.y),dW=cross(sub(S.controls[1].w,S.controls[0].w),S.y);
 // Combine BEFORE division: d(g_0s)/ds cancels identically from the s row.
 function rhs(sigma,sgn,V,ds,rootRatio){
  const x=(sigma+H)/Math.PI,{f,D}=S.values(x),a=mix(S.controls[0].a,S.controls[1].a,f),w=mix(S.controls[0].w,S.controls[1].w,f),L=1+dot(a,S.y),W=cross(w,S.y),df=smoothD(x)/Math.PI;
  if(x>.5){const r=tail(x);for(let i=0;i<3;i++)W[i]=S.ends[1].W[i]-dW[i]*r;}
  const beta=[W[0],W[1],face*W[2]],N2=L*L,C=L*L-W[2]*W[2],Q=S.pt-W[0]*S.p[0]-W[1]*S.p[1],ks=sgn*Math.sqrt(Math.max(0,D)/N2),kt=(-Q+beta[2]*ks)/C,k=[kt,S.p[0]-beta[0]*kt,S.p[1]-beta[1]*kt,ks];
  const F=[-2*L*dL+2*dot(W,dW),dW[0],dW[1]],d3=face*df*dW[2],direct=F.map(v=>ds*df*v);let divided;
  if(rootRatio!==undefined)divided=F.map(v=>rootRatio*Math.sqrt(N2)*df*v/sgn);
  else if(D>0)divided=F.map(v=>ds*df*v*Math.sqrt(N2)/(sgn*Math.sqrt(D)));
  else if(df===0&&(F.every(v=>v===0)||S.zero!==null&&Math.abs(2*S.coeff[2]*S.zero+S.coeff[1])>64*Number.EPSILON*Math.max(...S.coeff.map(Math.abs))))divided=[0,0,0];
  else if(ds===0&&df===0)divided=[0,0,0];
  else throw Error('零厚度标架输运存在尚未收敛的非可去临界项');
  const inv=p=>{const t=(dot(beta,p.slice(1))-p[0])/N2;return [t,...p.slice(1).map((v,i)=>v-beta[i]*t)];};
  return V.map(v=>{const common=divided[0]*k[0]+divided[1]*k[1]+divided[2]*k[2],lo=[direct[0]*v[0]+direct[1]*v[1]+direct[2]*v[2]+2*ds*d3*v[3]+v[3]*common,direct[1]*v[0]+divided[1]*k[0]*v[3],direct[2]*v[0]+divided[2]*k[0]*v[3],-k[0]*(divided[0]*v[0]+divided[1]*v[1]+divided[2]*v[2])-v[0]*(divided[1]*k[1]+divided[2]*k[2])];return mul(inv(lo),-.5);});
 }
 function integrate(N){let V=input.map(v=>v.slice());for(const [a,b,sgn] of legs){
   const simple=S.reflected&&Math.abs(2*S.coeff[2]*S.zero+S.coeff[1])>64*Number.EPSILON*Math.max(...S.coeff.map(Math.abs)),endpoint=simple?Math.PI:1,h=endpoint/N;
   const deriv=(u,V)=>{const f=simple?(1-Math.cos(u))/2:u,sigma=a+(b-a)*f,ds=(b-a)*(simple?Math.sin(u)/2:1);let ratio;
    if(simple&&(u===0||u===Math.PI)){const atRoot=Math.abs(sigma-S.turn)<1e-12;if(atRoot){const x=(sigma+H)/Math.PI,derivative=(2*S.coeff[2]*S.zero+S.coeff[1])*smoothD(x)/Math.PI,sign=u===0?1:-1;ratio=(b-a)/Math.sqrt(sign*derivative*(b-a));}else ratio=0;}
    return rhs(sigma,sgn,V,ds,ratio);
   };
   for(let j=0;j<N;j++){const u=j*h,shift=(r,t)=>V.map((v,i)=>add(v,mul(r[i],t))),a1=deriv(u,V),a2=deriv(u+h/2,shift(a1,h/2)),a3=deriv(u+h/2,shift(a2,h/2)),a4=deriv(j===N-1?endpoint:u+h,shift(a3,h));V=V.map((v,i)=>add(v,mul(add(add(a1[i],mul(a2[i],2)),add(mul(a3[i],2),a4[i])),h/6)));}
  }return V;}
 let old=integrate(32),result;for(let n=64;n<=4096;n*=2){result=integrate(n);const err=Math.max(...result.map((v,i)=>norm(sub(v,old[i]))));if(err<2e-9*Math.max(1,...result.map(norm)))break;if(n===4096)throw Error('零厚度标架输运未达到误差要求');old=result;}
 const end=S.at(S.target),endKap=S.target?1:-1;return result.map(v=>[end.L*v[0],v[1]+end.W[0]*v[0],v[2]+end.W[1]*v[0],face*v[3]+end.W[2]*v[0]]);
}
// External APIs keep the existing mouth-local convention. Internally the
// A normal is unfolded once, for polar vectors and axial controls alike.
const unfoldFour=(v,side)=>[v[0],v[1],v[2],(side?1:-1)*v[3]];
function scatter(controls,side,y,K,options={}){
 const developed=scatterDeveloped(controls.map(P.unfold),side,y,unfoldFour(K,side),{...options,direction:(side?1:-1)*(options.direction||1)});
 return {...developed,k:unfoldFour(developed.k,developed.target),inputK:K.slice(),developed};
}
function transport(S,vectors){return transportDeveloped(S.developed,vectors.map(v=>unfoldFour(v,S.side))).map(v=>unfoldFour(v,S.target));}
function crossThin(g,hit,k,aux){
 if(hit.rim)return P.crossThinRim(g,hit,k,aux);
 const i=hit.i,pair=i>>1,t=hit.localTime,y=g.gluingVector(i,[hit.p[0],hit.p[1],0],true),K=g.gluingFour(i,g.localFour(i,k,t),true),controls=P.data(g,pair,t);
 let S;try{S=scatter(controls,i%2,y,K);}catch(e){if(!e.thinCritical)throw e;S=P.resolveThinCritical(g,hit,K,controls,y,e.thinCritical);}
 const j=2*pair+S.target,ev=g.worldEvent(j,t,g.gluingVector(j,y)),V=transport(S,aux.map(v=>g.gluingFour(i,g.localFour(i,v,t),true)));
 const state={chart:0,q:ev.q};if(S.critical==='exit-tangent'&&!S.reflected)state.thinContact=j;
 return {state,time:ev.time,k:g.worldFour(j,g.gluingFour(j,S.k),t),vectors:V.map(v=>g.worldFour(j,g.gluingFour(j,v),t)),reflected:S.reflected,thinBranch:S.critical};
}
P.thinScatter=scatter;P.thinTransport=transport;P.crossThin=crossThin;
})(globalThis);
