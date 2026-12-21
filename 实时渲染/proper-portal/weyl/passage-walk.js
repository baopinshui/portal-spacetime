// k is a frame vector. Only install() changes its affine units. Carry the
// camera tetrad through the same Lorentz map as the ray, with no dilation.
const PassageWalk=(()=>{
 const P=ProperPortal,{add,sub,mul,dot,norm}=P;
 const local=(g,i,V)=>P.original.localFour.call(g,i,V);
 const world=(g,i,V)=>P.original.worldFour.call(g,i,V);
 function hit(g,i,Q,t,K,max,contact,regular){
  const C=g.proper.cuts[i],R=C.r;
  const p=P.original.localEvent.call(g,i,t,Q),[x,y,z]=p.q,[l,u,v,w]=local(g,i,K);
  const A=u*u+v*v,B=x*u+y*v,D=x*x+y*y-R*R,S=C.sign;
  const last=contact?.i===i?contact.kind:0;
  if(last===4&&!C.skew&&!C.inset&&!g.proper.tracks[i].active&&B>=0)return null;
  if((last===2||last===5)&&S*w>Math.max(0,l))return null;
  let best=null,outer=[[0,max]];
  const accept=(d,kind)=>{if(d>0&&d<=max){best={t:d,i,kind};max=d;}};
  if(A>0){
   const roots=last===1&&!C.skew||last===3?[0,-2*B/A]:PortalMotion.quadratic(A,2*B,D);
   if(roots.length===2)outer=[[0,Math.min(...roots)],[Math.max(0,...roots),max]];
   for(const d of roots){
    if(!(d>0&&d<=max))continue;
    const Z=S*(z+d*w),T=p.time+d*l;
    if(Z<C.low||Z>Math.max(C.h,C.grow?T+C.b:C.h)||C.skew&&Z>C.start)continue;
    const e=g.localEvent(i,t+d*K[0],add(Q,mul(K.slice(1),d))),a=S*e.q[2];
    const depth=g.a*PortalScale.local(g.scales[i],e.time).l;
    if(a>depth)accept(d,1);
    else if(a>=-depth&&B+d*A>0)accept(d,3);
   }
  }else if(D<0)outer=[];
  if(C.skew){
   const [a,b]=C.skew,r=x-a*(S*z-C.start),s=y-b*(S*z-C.start),h=u-a*S*w,f=v-b*S*w;
   const aa=h*h+f*f,bb=r*h+s*f;
   if(aa>0)for(const d of last===1?[-2*bb/aa]:PortalMotion.quadratic(aa,2*bb,r*r+s*s-R*R)){
    const Z=S*(z+w*d);
    if(Z>C.start&&Z<=Math.max(C.h,C.grow?p.time+l*d+C.b:C.h))accept(d,1);
   }
  }
  for(let j=0;j<=(C.grow?1:0);j++){
   const a=j?S*w-l:S*w;
   if(!a||last===2+j*3)continue;
   const d=(j?p.time+C.b-S*z:C.h-S*z)/a;
   if(!(d>0&&d<=max))continue;
   if(C.grow&&((p.time+l*d+C.b>C.h)!==!!j))continue;
   const shift=C.skew?S*(z+d*w)-C.start:0;
   if((x+d*u-shift*(C.skew?.[0]||0))**2+(y+d*v-shift*(C.skew?.[1]||0))**2<R*R)accept(d,2+j*3);
  }
  if(last!==4&&last!==3||C.inset||g.proper.tracks[i].active&&!g.proper.tracks[i].axialRoll){
   for(const [l,r] of outer){
    const span=Math.min(max,r)-l;if(!(span>0))continue;
    const h=regular.call(g,i,add(Q,mul(K.slice(1),l)),t+l*K[0],K,span);
    if(h&&(C.inset||!h.face)&&(h.t+l>1e-11||!last)&&h.t<=span)return {...h,t:l+h.t,kind:4};
   }
  }
  return best;
 }
 function enter(g,h,state,t,k,vs){
  const i=h.i,j=i^1,kind=h.kind,bi=g.scales[i].b,bj=g.scales[j].b;
  if(kind===4)return g._enter4(h,k,vs);
  if(kind===3){
   const E=g.localEvent(i,t,state.q),q=g.gluingVector(i,E.q,true),phi=Math.atan2(q[1],q[0]);
   const c=Math.cos(phi),f=Math.sin(phi),kap=i%2?1:-1,s=g.proper.cuts[i].sign;
   if(g.proper.cuts[i].inset){
    const T=PortalScale.local(g.scales[i],E.time),map=v=>{
     const w=g.gluingFour(i,g.localFour(i,v,E.time),true);w[3]*=-kap*s;return w;
    };
    q[2]*=-kap*s;
    return {state:{pair:i>>1,chart:s<0?1:2,q:mul(q,1/T.l)},time:T.t,k:map(k),vectors:vs.map(map),gain:1/T.l};
   }
   const map=v=>{const [T,x,y,z]=g.gluingFour(i,g.localFour(i,v,E.time),true);
    return [T,-kap*s*z,s*(c*x+f*y),c*y-f*x];};
   return {state:{pair:i>>1,chart:3,q:[-kap*s*q[2]/bi,-s*Math.PI/2,phi]},time:E.time/bi,k:map(k),vectors:vs.map(map),gain:1/bi};
  }
  const E=P.original.localEvent.call(g,i,t,state.q);
  function pair(v){const w=g.gluingFour(i,v,true);w[3]*=-1;return g.gluingFour(j,w);}
  const out=mul(pair([E.time,...E.q]),bj/bi);
  if(kind===2)out[3]=g.proper.cuts[j].sign*g.proper.cuts[j].h;
  const e=P.original.worldEvent.call(g,j,out[0],out.slice(1));
  const map=v=>world(g,j,pair(local(g,i,v)));
  return {state:{chart:0,pair:0,q:e.q,cutContact:{i:j,kind}},time:e.time,k:map(k),vectors:vs.map(map),gain:bj/bi};
 }
 function exit(g,st,t,k,vs,sig){
  const i=2*(st.pair||0)+(g.proper.cuts[2*(st.pair||0)].sign===-sig?0:1);
  const T=PortalScale.common(g.scales[i],t),b=T.l,kap=i%2?1:-1,rim=st.chart===3;
  const c=Math.cos(st.q[2]),f=Math.sin(st.q[2]);
  const a=rim?[g.R*c,g.R*f,sig*kap*st.q[0]]:[st.q[0],st.q[1],sig*kap*st.q[2]];
  const e=g.worldEvent(i,T.t,mul(g.gluingVector(i,a),b));
  const map=([u,x,y,z])=>g.worldFour(i,g.gluingFour(i,rim?[u,-sig*y*c-z*f,-sig*y*f+z*c,sig*kap*x]:[u,x,y,sig*kap*z]),T.t);
  return {state:{chart:0,pair:0,q:e.q,...(rim?{cutContact:{i,kind:3}}:{})},time:e.time,k:map(k),vectors:vs.map(map),gain:b};
 }
 function windowExit(g,st,t,k,vs,max){
  const sig=st.chart===1?1:-1,i=2*(st.pair||0)+(g.proper.cuts[2*(st.pair||0)].sign===-sig?0:1);
  const r=exit(g,st,t,k,vs,sig),R=g.proper.cuts[i].r;
  const [x,y]=P.original.localEvent.call(g,i,r.time,r.state.q).q;
  const V=mul(r.k,r.gain),[,u,v]=local(g,i,V),a=u*u+v*v,b=x*u+y*v,c=x*x+y*y-R*R;
  if(c< -1e-10*R*R){r.distance=0;delete r.state.cutContact;return r;}
  if(!(b<0))return null;
  const d=b*b-a*c;if(!(d>0))return null;
  const h=Math.max(0,c/(-b+Math.sqrt(d)));if(h>max)return null;
  r.distance=h;r.state.q=add(r.state.q,mul(V.slice(1),h));r.time+=V[0]*h;r.state.cutContact={i,kind:3};
  return r;
 }
 return {hit,enter,exit,windowExit};
})();
