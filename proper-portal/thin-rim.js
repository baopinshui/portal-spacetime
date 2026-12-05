/* Blow-up of the rounded edge at fixed exterior initial data, a/h=pi/2.
 * The cross section survives as a regular surface: b=pi/2-cos(sigma)>0.
 * All h factors are cancelled before evaluation. No tiny substitute radius. */
(function(root){'use strict';const P=root.ProperPortal,{add,sub,mul,dot,norm,cross}=P,H=Math.PI/2;
const smooth=x=>x*x*x*(10+x*(-15+6*x)),sum=(v,a)=>v.reduce((s,x,i)=>add(s,mul(x,a[i])),[0,0,0,0]);
function metric(C,y,st){
 const rim=st.chart===3,s=rim?st.q[0]:st.q[2],theta=rim?st.q[1]:0,sg=st.chart===2?-1:1,S=Math.sin(s),cs=Math.cos(s),b=H-cs,cb=Math.cos(theta),sb=Math.sin(theta),x=Math.max(0,Math.min(1,(s+H)/Math.PI)),f=smooth(x),df=30*x*x*(1-x)*(1-x)/Math.PI,si=rim?0:2;
 const a=add(mul(C[0].a,1-f),mul(C[1].a,f)),w=add(mul(C[0].w,1-f),mul(C[1].w,f)),L=1+dot(a,y),W=cross(w,y),Ld=df*dot(sub(C[1].a,C[0].a),y),Wd=mul(cross(sub(C[1].w,C[0].w),y),df);
 const Z=rim?[[S*cb,0,sb],[-b*sb,0,b*S*cb],[0,1,0]]:[[1,0,0],[0,1,0],[0,0,sg]],sc=rim?[1,b,1]:[1,1,1],dZ=Array.from({length:3},()=>Array.from({length:3},()=>[0,0,0])),dg=Array.from({length:3},()=>[0,0,0]);
 if(rim){dZ[0]=[[cs*cb,0,0],[-S*sb,0,(S*S+b*cs)*cb],[0,0,0]];dZ[1]=[[-S*sb,0,cb],[-b*cb,0,-b*S*sb],[0,0,0]];dg[0]=[0,2*b*S,0];}
 const dN=[0,0,0,0],dW=Array.from({length:4},()=>[0,0,0]);dN[si+1]=Ld;dW[si+1]=Wd;
 const M=P.admMetric({Z,sc,dZ,dg,si},L,W,dN,dW);
 const fromAmbient=K=>{const t=K[0]/L,relative=sub(K.slice(1),mul(W,t));return [t,...Z.map((e,i)=>dot(e,relative)/(sc[i]*sc[i]))];};
 const toAmbient=k=>[L*k[0],...add(mul(W,k[0]),P.sum(Z,k.slice(1)))];
 return {...M,fromAmbient,toAmbient,b,si,frame:M.solve};
}

function scatter(C,y,K,vectors,side){
 const L=1+dot(C[side].a,y),W=cross(C[side].w,y),relative=sub(K.slice(1),mul(W,K[0]/L)),speed=Math.hypot(relative[0],relative[2]);
 if(speed===0)throw Error('精确门沿上的切向初值需要附加侧别，未发生横向穿越');
 let st,k,vs;
 if(relative[0]<0){const beta=Math.atan2(-relative[2],-relative[0]);st={chart:3,q:[side?H:-H,beta,0]};}
 else {const face=-Math.sign(relative[2]);if(!face)throw Error('零厚度门沿没有入射交点');st={chart:face>0?1:2,q:[-relative[0]*H/Math.abs(relative[2]),0,side?H:-H]};}
 C=C.map(P.unfold);const cap=side?1:-1,unfold=v=>[v[0],v[1],v[2],cap*v[3]];let M=metric(C,y,st);k=M.fromAmbient(unfold(K));vs=vectors.map(unfold).map(M.fromAmbient);let elapsed=0,step=.02/Math.max(1,norm(k));
 const rk=(st,k,vs,h)=>{const q=st.q,deriv=(q,k,vs)=>{const M=metric(C,y,{...st,q}),G=M.gamma(k);return {q:k.slice(1),k:mul(G,-1),vs:vs.map(v=>mul(sub(sub(M.gamma(add(k,v)),G),M.gamma(v)),-.5))};},shift=(r,t)=>[add(q,mul(r.q,t)),add(k,mul(r.k,t)),vs.map((v,i)=>add(v,mul(r.vs[i],t)))],a=deriv(q,k,vs),b=deriv(...shift(a,h/2)),c=deriv(...shift(b,h/2)),d=deriv(...shift(c,h)),combine=(v,A,B,C,D)=>add(v,mul(add(add(A,mul(B,2)),add(mul(C,2),D)),h/6));return {q:combine(q,a.q,b.q,c.q,d.q),k:combine(k,a.k,b.k,c.k,d.k),vs:vs.map((v,i)=>combine(v,a.vs[i],b.vs[i],c.vs[i],d.vs[i]))};};
 for(let n=0;n<20000;n++){
  M=metric(C,y,st);const si=M.si,s=st.q[si],ds=k[si+1];
  if(elapsed>0&&Math.abs(s)>=H-2e-12&&s*ds>0){st.q[si]=Math.sign(s)*H;M=metric(C,y,st);const out=v=>{const a=M.toAmbient(v);a[3]*=Math.sign(s);return a;};return {k:out(k),vectors:vs.map(out),target:s>0?1:0,reflected:(s>0?1:0)===side,iterations:n,kind:'resolved-rim-blowup'};}
  if(st.chart===3&&Math.abs(st.q[1])>=H-2e-12&&st.q[1]*k[2]>0){const face=Math.sign(st.q[1]),convert=v=>[v[0],-face*M.b*v[2],v[3],v[1]];k=convert(k);vs=vs.map(convert);st={chart:face>0?1:2,q:[0,st.q[2],st.q[0]]};continue;}
  if(st.chart!==3&&st.q[0]>=-2e-12&&k[1]>0){const face=st.chart===1?1:-1,convert=v=>[v[0],v[3],-face*v[1]/M.b,v[2]];k=convert(k);vs=vs.map(convert);st={chart:3,q:[st.q[2],face*H,st.q[1]]};continue;}
  let distance=Math.abs(ds)>1e-16?(H-Math.sign(ds)*s)/Math.abs(ds):Infinity;
  if(st.chart===3&&Math.abs(k[2])>1e-16)distance=Math.min(distance,(H-Math.sign(k[2])*st.q[1])/Math.abs(k[2]));
  if(st.chart!==3&&k[1]>1e-16)distance=Math.min(distance,-st.q[0]/k[1]);
  const h=Math.min(step,Math.max(1e-13,.85*distance)),one=rk(st,k,vs,h),a=rk(st,k,vs,h/2),two=rk({...st,q:a.q},a.k,a.vs,h/2),error=Math.max(norm(sub(one.q,two.q)),norm(sub(one.k,two.k)),...two.vs.map((v,i)=>norm(sub(v,one.vs[i]))));
  if(error<2e-11){st.q=two.q;k=two.k;vs=two.vs;elapsed+=h;}
  step=h*Math.max(.2,Math.min(2,.85*Math.pow(2e-11/Math.max(error,1e-30),.2)));
 }
 throw Error('门沿缩放轨迹未在积分预算内离开，不能宣称存在瞬时散射极限');
}
function crossRim(g,hit,k,aux){
 const i=hit.i,pair=i>>1,t=hit.localTime,y=g.gluingVector(i,hit.p,true),angle=Math.atan2(y[1],y[0]),er=[Math.cos(angle),Math.sin(angle),0],ep=[-er[1],er[0],0],local=v=>[dot(v,er),dot(v,ep),v[2]],world=v=>[er[0]*v[0]+ep[0]*v[1],er[1]*v[0]+ep[1]*v[1],v[2]],four=v=>[v[0],...local(v.slice(1))],inverse=v=>[v[0],...world(v.slice(1))];
 const C=P.data(g,pair,t).map(c=>({a:local(c.a),w:local(c.w)})),K=four(g.gluingFour(i,g.localFour(i,k,t),true)),V=aux.map(v=>four(g.gluingFour(i,g.localFour(i,v,t),true))),S=scatter(C,[g.R,0,0],K,V,i%2),j=2*pair+S.target,ev=g.worldEvent(j,t,g.gluingVector(j,y));
 return {state:{chart:0,q:ev.q},time:ev.time,k:g.worldFour(j,g.gluingFour(j,inverse(S.k)),t),vectors:S.vectors.map(v=>g.worldFour(j,g.gluingFour(j,inverse(v)),t)),reflected:S.reflected,thinBranch:S.kind};
}
P.thinRimScatter=scatter;P.crossThinRim=crossRim;
})(globalThis);
