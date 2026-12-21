// Scale is relative to the shared throat. Sinusoids use each centre's proper
// time in seconds. Integrating dt_i/lambda and inverting the phase is analytic.
const PortalScale=(()=>{
 const TAU=2*Math.PI, delta=(t,z)=>2*Math.atan2(z*Math.sin(t),1-z*Math.cos(t));
 function spec(m){
  const b=m.weylScale??1,p=m.pulse||{},e=p.amplitude??0,period=p.period??10,phase=(p.phase??0)*Math.PI/180;
  if(!(Number.isFinite(b)&&b>0&&Number.isFinite(e)&&e>=0&&e<1&&Number.isFinite(period)&&period>0&&Number.isFinite(phase)))throw Error('尺度须为正数，正弦振幅须在 [0, 1) 内，周期须为正数。');
  const om=TAU/(period*(m.unitC||1)),r=Math.sqrt((1-e)*(1+e)),z=e/(1+r),psi=phase+delta(phase,-z),v=b*r;
  return {b,e,om,r,z,psi,phase,v,top:b*(1+e),rate:b*e*om};
 }
 function local(s,t){
  if(!s.e)return {l:s.b,t:t/s.b,H:0};
  const u=s.om*t+s.phase;
  return {l:s.b*(1+s.e*Math.cos(u)),t:(t+(delta(u,-s.z)+s.phase-s.psi)/s.om)/s.v,H:-s.rate*Math.sin(u)};
 }
 function common(s,t){
  if(!s.e)return {l:s.b,t:t*s.b,H:0,Hd:0};
  const u=s.om*s.v*t+s.psi,dt=(delta(u,s.z)+s.psi-s.phase)/s.om,theta=u+s.om*dt+s.phase-s.psi,l=s.b*(1+s.e*Math.cos(theta));
  return {l,t:s.v*t+dt,H:-s.rate*Math.sin(theta),Hd:-s.rate*s.om*Math.cos(theta)*l};
 }
 function prepare(g){
  if(!g.mouths.length||g.mouths.length>16||g.mouths.length%2)throw Error('请设置 1 至 8 对完整的门。');
  const a=g.mouths.map(spec);
  g.scales=a;g.pulsing=a.some(p=>p.e>0);g.scaled=g.pulsing||a.some(p=>p.b!==1);
  // An end scale maps the pair's own reference chart to exterior metres.
  // The first pair retains the scene's original params for old documents.
  g.shapes=[];g.distinct=false;
  for(let j=0;j<a.length;j+=2){
   const m=g.mouths[j],p=j&&m.pairShape?{...m.pairShape}:{R:g.R,a:g.a,h:g.h};
   if(ProperPortal.movingMouths(g.mouths.slice(j,j+2)))p.h=2*p.a/Math.PI;
   if(!(p.R>0&&p.a>=0&&p.h>=0&&[p.R,p.a,p.h].every(Number.isFinite)))throw Error('R 须为正数，a 和 h 须为非负数。');
   if(j&&m.pairShape)m.pairShape={...p};
   for(const s of [a[j],a[j+1]]){
    if(!(s.b*p.R>0&&Number.isFinite(s.top*p.R)))throw Error('无效门半径。');
    if((s.e||s.b!==1)&&!(p.h>0&&p.h<p.a))throw Error('不等大门采用正则有限厚度模型，请设置 0 < h < a。');
   }
   g.distinct||=p.R!==g.R||p.a!==g.a||p.h!==g.h;
   g.shapes.push({...p,L:Math.PI*p.h/2,B:p.a,eps:1e-10*Math.max(1,p.R,p.a,p.h)});
  }
  g.hasSingular=g.shapes.some(p=>p.h>0&&p.h>=p.a);
  if(g.shapes.some(p=>(p.h===0)!==(g.h===0)))throw Error('当前渲染器无法在同一场景混用零厚通道和有限厚度通道。');
  if(g.hasSingular&&(g.scaled||ProperPortal.movingMouths(g.mouths)))throw Error('h ≥ a 的奇异通道暂时不能与缩放或非惯性门混用。');
  g.pairUniforms=new Float32Array(g.shapes.flatMap(p=>[p.R,p.a,p.h]));
  g.charts=null;
 }
 function chart(g,j){
  g=g.parentAtlas||g;
  if(!g.distinct||!j)return g;
  if(!g.charts)g.charts=new Map();
  if(!g.charts.has(j)){
   if(!g.shapes[j])throw Error('指定门对不存在。');
   const c=Object.assign(Object.create(g),g.shapes[j],{parentAtlas:g});
   g.charts.set(j,c);
  }
  return g.charts.get(j);
 }
 function peak(m){return (m.weylScale??1)*(1+(m.pulse?.amplitude||0));}
 function shape(g,j){const l=g.scales[j].top,p=g.shapes[j>>1];return {R:p.R*l,a:p.a*l,h:p.h*l,B:p.a*l};}
 function gauge(g,st,t){
  if(!g.scaled||!st.chart)return 1;
  g=chart(g,st.pair);
  const s=st.q[st.chart===3?0:2],x=(s+g.L)/(2*g.L),w=x*x*x*(10+x*(-15+6*x)),i=2*(st.pair||0);
  return common(g.scales[i],t).l**(1-w)*common(g.scales[i+1],t).l**w;
 }
 function current(g,st,t){return (st.ruler??1)*gauge(g,st,t);}
 // Intersect a breathing world tube using its comoving normal velocity.
 // The enclosing sphere only bounds the search, never the returned surface.
 function hit(g,i,X,K,max){
  const P=ProperPortal,tr=g.proper.tracks[i],s=g.scales[i],rad=(g.R+g.a)*s.top;
  const inside=tr.active&&P.tubeRange(tr,X,K,rad,max);
  let lo=inside?inside[0]:Infinity,hi=inside?inside[1]:-Infinity;
  // A finite motion has two inertial continuations on which the radius
  // still changes. Cut the local bounding box at the terminal rest slice.
  if(!tr.loop)for(const sign of tr.active?[-1,1]:[0]){
   const F=tr.at(sign===0?0:sign<0?tr.start:tr.end);
   const q=P.invFour(F.F,P.sub(X,F.z)),v=P.invFour(F.F,K);
   const I=P.boxRange(q,v,[sign>0?0:-Infinity,-rad,-rad,-rad],[sign<0?0:Infinity,rad,rad,rad],max);
   if(I){lo=Math.min(lo,I[0]);hi=Math.max(hi,I[1]);}
  }
  const W=tr.active?tr.peakOmega:0,A=tr.maxAccel||0;
  for(let j=0;j<4096&&lo<=hi;j++){
   const Y=P.add(X,P.mul(K,lo)),y=g.localEvent(i,Y[0],Y.slice(1)),p=y.q,F=tr.at(y.time),k=P.invFour(F.F,K);
   const a=local(s,y.time),R=g.R*a.l,b=g.a*a.l,r=Math.hypot(p[0],p[1]),dr=Math.max(0,r-R),len=Math.hypot(dr,p[2]),d=len-b;
   const dt=k[0]/(1+P.dot(F.a,p)),v=P.sub(k.slice(1),P.mul(P.cross(F.w,p),dt));
   const slope=len?((dr?(p[0]*v[0]+p[1]*v[1])*dr/r:0)+p[2]*v[2])/len-(g.R*dr/len+g.a)*a.H*dt:0;
   if(Math.abs(d)<1e-10*rad&&slope<0)return {t:lo,p,i,face:r<=R?Math.sign(p[2]):0,localTime:y.time,localK:k};
   const speed=P.norm(k.slice(1))+(W*P.norm(p)+s.rate*(g.R+g.a))*Math.abs(dt);
   if(!speed)return null;
   const step=Math.min(.25/Math.max(1e-30,(W+A+s.om)*Math.abs(dt)),Math.abs(d)/speed*.87);
   lo+=Math.max(step,1e-11*rad/P.norm(K));
  }
  if(lo<=hi)throw Error('伸缩门求交超过预算');
  return null;
 }
 return {prepare,spec,local,common,peak,shape,gauge,current,hit,chart};
})();
