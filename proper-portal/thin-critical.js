/* Critical branches use the new fixed-exterior-data, a=pi*h/2 family.
 * With N=1, zero canonical spatial momentum stays zero. A steady axial
 * ray then follows -beta and approaches a zero-spin section asymptotically;
 * the old embedded metric's reflection rule does not apply. */
(function(root){'use strict';const P=root.ProperPortal,{norm,sub,dot}=P;
function uniformRotation(tr){return !tr.active||tr.linearCenter&&tr.keys.every(k=>norm(sub(k.w,tr.keys[0].w))===0);}
function sweptRest(g,hit,K,C,y,critical){
 const pair=hit.i>>1,tr=g.proper.tracks.slice(2*pair,2*pair+2),zero=v=>norm(v)<1e-14;
 if(critical.kind!=='exit-tangent'||!tr.every(uniformRotation)||!C.every(c=>zero(c.a))||Math.hypot(K[1],K[2])>1e-13*Math.abs(K[0])||P.md(K,K)>=0)return false;
 const side=hit.i%2,A=C[side],B=C[1-side],W=P.cross(A.w,y);
 return zero(B.w)&&Math.abs(A.w[2])<1e-14&&Math.abs(W[2])>1e-13;
}
// Axial momentum also decouples, covering null and spacelike tangents.
function steadyAxial(g,hit,K,C,y,critical){
 if(!['exit-tangent','interior-double-root'].includes(critical.kind)||!g.proper.tracks.slice(2*(hit.i>>1),2*(hit.i>>1)+2).every(uniformRotation)||C.some(c=>norm(c.a)!==0))return false;
 const a=P.unfold(C[0],0).w,b=C[1].w,axis=norm(a)>0?a:b,mag=norm(axis);if(!mag||Math.abs(axis[2])>1e-13*mag||dot(a,b)>0||norm(P.cross(a,b))>1e-13*mag*mag)return false;
 return Math.abs(K[3])<=1e-13*norm(K)&&Math.abs(axis[0]*K[2]-axis[1]*K[1])<=1e-13*mag*norm(K)&&Math.abs(P.cross(C[hit.i%2].w,y)[2])>0;
}
// Independent finite-thickness reference with adaptive error control. It is
// used for classification, not as a silent replacement of zero by one epsilon.
function reference(g,hit,K,h,aux=[]){
 const fg=new root.PortalGeometry({R:g.R,a:Math.PI*h/2,h,mouths:g.mouths});P.setup(fg);
 const i=hit.i,t=hit.localTime,X=g.worldEvent(i,t,hit.p),worldK=g.worldFour(i,g.gluingFour(i,K),t),rel=Math.abs(P.localTangent(g.proper.tracks[i].local([X.time,...X.q]),worldK)[3]);
 const back=Math.min(2,Math.max(12*h/Math.max(rel,1e-5),.02)),pos=P.sub(X.q,P.mul(worldK.slice(1),back)),time=X.time-back*worldK[0],entryHit=fg.intersectMouth4(i,pos,time,worldK,2*back);
 if(!entryHit)throw Error('临界有限厚度参考未找到同一入射分支');
 const entry=fg._enter4(entryHit,worldK,aux),pair=i>>1,source=i%2;
 let st=entry.state,z=[entryHit.localTime,...st.q],M=P.metric(fg,st,z[0]),k=M.toCoord(entry.k),vs=entry.vectors.map(M.toCoord),step=h/10,iterations=0;
 const tol=Math.max(3e-14,h*h*1e-9),start=z[0];
 for(;iterations<24000;iterations++){
  M=P.metric(fg,st,z[0]);const si=st.chart===3?1:3,s=z[si],ds=k[si];
  if(Math.abs(s)>=fg.L-1e-12*h&&s*ds>0){
   const side=s>0?1:0,frame=P.metric(fg,st,z[0]).toFrame(k),vectors=P.metric(fg,st,z[0]).toFrame;
   const q=z.slice(1);q[si-1]=Math.sign(s)*fg.L;const out=fg._exit4({...st,q},z[0],frame,vs.map(vectors),Math.sign(s));
   return {reflected:side===source,time:z[0],delay:z[0]-hit.localTime,k:out.k,localK:g.gluingFour(2*pair+side,g.localFour(2*pair+side,out.k,z[0]),true),iterations,h};
  }
  const rimExit=st.chart===3&&Math.abs(z[2])>=Math.PI/2-2e-12&&z[2]*k[2]>0,faceExit=st.chart!==3&&Math.hypot(z[1],z[2])>=g.R-2e-12*h&&z[1]*k[1]+z[2]*k[2]>0;
  if(rimExit||faceExit){const frame=M.toFrame(k),V=vs.map(M.toFrame),r=rimExit?fg.rimToFace(st,frame.slice(1),V.map(v=>v.slice(1)),Math.sign(z[2])):fg.faceToRim(st,frame.slice(1),V.map(v=>v.slice(1)));st=r.state;z=[z[0],...st.q];M=P.metric(fg,st,z[0]);k=M.toCoord([frame[0],...r.dir]);vs=V.map((v,j)=>M.toCoord([v[0],...r.vectors[j]]));continue;}
  let distance=Math.abs(ds)>1e-18?(fg.L-Math.sign(ds)*s)/Math.abs(ds):Infinity;
  if(st.chart===3&&Math.abs(k[2])>1e-18)distance=Math.min(distance,(Math.PI/2-Math.sign(k[2])*z[2])/Math.abs(k[2]));
  if(st.chart!==3){const rho=Math.hypot(z[1],z[2]),dr=(z[1]*k[1]+z[2]*k[2])/Math.max(rho,1e-30);if(dr>0)distance=Math.min(distance,(g.R-rho)/dr);}
  step=Math.min(step,.1,Math.max(1e-15,distance*.85));
  const one=P.rk(fg,st,z,k,vs,step),a=P.rk(fg,st,z,k,vs,step/2),two=P.rk(fg,st,a.z,a.k,a.vs,step/2);
  const error=Math.max(...two.k.map((v,j)=>Math.abs(v-one.k[j])*(st.chart===3&&(j===2||j===3)?h:1)),Math.abs(two.z[si]-one.z[si])/h,...two.vs.flatMap((v,j)=>v.map((x,l)=>Math.abs(x-one.vs[j][l])*(st.chart===3&&(l===2||l===3)?h:1))));
  if(error<=tol||step<1e-14){z=two.z;k=two.k;vs=two.vs;st={...st,q:z.slice(1)};}
  step*=Math.max(.2,Math.min(2,.85*Math.pow(tol/Math.max(error,1e-30),.2)));
  if(Math.abs(z[0]-start)>100)throw Error('临界轨迹有有限时间滞留，不能使用瞬时散射');
 }
 throw Error('临界极限参考未收敛，尚不能确定延拓');
}
function resolve(g,hit,K,C,y,critical){
 if(sweptRest(g,hit,K,C,y,critical)||steadyAxial(g,hit,K,C,y,critical)){
  const error=new Error('新度规的临界轨迹渐近滞留于零转速截面，不能用瞬时透射或反射替代；请使用有限厚度');error.thinTrapped=true;throw error;
 }
 if(critical.kind==='entrance-tangent')throw Error('零厚度入射切触需指定从哪一侧趋近；没有法向穿越时不应触发过门');
 const trials=[];let selected;
 for(const scale of [1e-3,3e-4,1e-4,3e-5,1e-5,3e-6]){
  const r=reference(g,hit,K,scale*Math.min(1,g.R));trials.push(r);
  const S=P.thinScatter(C,hit.i%2,y,K,{branch:r.reflected?'reflect':'transmit'}),err=norm(sub(r.localK,S.k));
  const recent=trials.slice(-3),vanishingDelay=recent.length===3&&recent.slice(1).every((q,j)=>Math.abs(q.delay)<.9*Math.abs(recent[j].delay)+1e-10);
  if(vanishingDelay&&recent.every(q=>q.reflected===r.reflected)&&err<1e-3*Math.max(1,norm(K))){selected=S;break;}
 }
 if(!selected)throw Error('临界分支的有限厚度收敛尚未确认，未指定虚假的透射或反射');
 selected.selection='converged-finite-thickness';selected.references=trials;return selected;
}
P.resolveThinCritical=resolve;P.thinReference=reference;P.isSweptRest=sweptRest;
})(globalThis);
