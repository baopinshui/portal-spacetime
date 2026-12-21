# External distances are physical, all throat coordinates are in the reference chart.
before(12225,read("scale.js")+"\nglobalThis.PortalScale=PortalScale;")
after(12244,"    root.PortalScale.prepare(this);")
edit(14165,'normalizeShape(g,g.mouths);','normalizeShape(g,g.mouths);PortalScale.prepare(g);')
edit(14340,'P.bounds=bounds;', 'P.tubeRange=tubeRange;P.boxRange=boxRange;P.bounds=bounds;')
edit(14163,'m=>m.motion?.harmonic','m=>m.pulse?.amplitude||m.motion?.harmonic')
edit(14165,'g.mouths.map(m=>new Track(m,g.R+g.a,g))',"""g.mouths.map((m,i)=>{
  const shape=PortalScale.shape(g,i),tr=new Track(m,shape.R+shape.a,shape);
  tr.section=shape;
  tr.peakOmega=tr.active?Math.max(...tr.keys.map(k=>norm(k.w))):0;
  return tr;
 })""")
edit(14165,'active=moving||thin','active=g.scaled||moving||thin')
edit(14165,'tracks[2*i].active||tracks[2*i+1].active','tracks[2*i].active||tracks[2*i+1].active||!!(g.scales[2*i].e||g.scales[2*i+1].e)')
edit(14167,'=>steady','=>!g.scales[2*i].e&&!g.scales[2*i+1].e&&steady')
edit(14168,'key,tracks,active,','key,tracks,segmented:!thin&&tracks.some(tr=>tr.active&&tr.loop&&!tr.spinAxis&&tr.peakOmega>0),active,')
# Proper-time controls evaluated at paired events. H=d lambda/d tau_i.
edit(14147,'s=g.proper.tracks[i].controls(t)','T=PortalScale.common(g.scales[i],t),s=g.proper.tracks[i].controls(T.t)')
edit(14147,'return {a:vec(s.a),w:mul(vec(s.w),det),ad:vec(s.ad),wd:mul(vec(s.wd),det)}','''const a=mul(vec(s.a),T.l),w=mul(vec(s.w),det*T.l);
 return {a,w,H:T.H,Hd:T.Hd,ad:add(mul(a,T.H),mul(vec(s.ad),T.l*T.l)),wd:add(mul(w,T.H),mul(vec(s.wd),det*T.l*T.l))}''')
L[14160]=""" const H=(1-b.f)*d[0].H+b.f*d[1].H,Hd=(1-b.f)*d[0].Hd+b.f*d[1].Hd,Hs=(d[1].H-d[0].H)*b.df;
 if(!g.pulsing)return admMetric(b,1+dot(a,b.y),cross(w,b.y),dN,dW);
 dW[0]=add(dW[0],mul(b.y,Hd));
 for(let i=0;i<3;i++)dW[1+i]=add(dW[1+i],add(mul(b.D[i],H),i===b.si?mul(b.y,Hs):zero()));
 const G=admMetric(b,1+dot(a,b.y),add(cross(w,b.y),mul(b.y,H)),dN,dW),lc=G.gamma;
 // C = H d tau in the g0 representative. Keep the full connection for
 // parallel transport and for both non-null causal types.
 G.H=H;G.gamma=k=>{const K=G.toFrame(k);return add(lc(k),sub(mul(k,2*H*k[0]),mul(G.solve([H,0,0,0]),md(K,K))));};
 return G;"""
# Local points used for containment tests/diagram markers are normalized.
edit(12952,'return this.localEvent(i,time,p).q;',"""const e=this.localEvent(i,time,p);return this.scaled?sc(e.q,1/PortalScale.local(this.scales[i],e.time).l):e.q;""")
edit(14180,'if(!tr.active)', '''const spec=this.scales[i];
 if(!spec.e){if(spec.b!==1)p=mul(p,spec.b);}
 const point=t=>spec.e?mul(p,PortalScale.local(spec,t).l):p;
 if(!tr.active&&!spec.e)''')
edit(14185,'tr.linearCenter?', '!tr.active||tr.linearCenter?')
edit(14185,'norm(p)','(spec.e?spec.top:1)*norm(p)',2)
edit(14187,'s=tr.at(t),X=add(s.z,sum(s.F.slice(1),p))','s=tr.at(t),y=point(t),X=add(s.z,sum(s.F.slice(1),y))')
edit(14189,'dot(s.a,p)','dot(s.a,y)')
edit(14189,'P.cross(s.w,p)','add(P.cross(s.w,y),spec.e?mul(p,PortalScale.local(spec,t).H):P.mul(p,0))')
for n,v in [(14195,'lo'),(14195,'hi'),(14199,'mid'),(14203,'(lo+hi)/2')]:edit(n,f'tr.event({v},p)',f'tr.event({v},point({v}))')
edit(14262,'if(this.a===0',"""if(this.scaled){
  if(this.scales[i].e)return PortalScale.hit(this,i,[t,...pos],k,max);
  const sh=PortalScale.shape(this,i);
  if(p.tracks[i].active)return hitDynamic({...sh,proper:p,mouths:this.mouths},i,[t,...pos],k,max);
  const e=this.localEvent(i,t,pos),v=this.localFour(i,k),r=root.PortalMotion.discHit(e.q,v.slice(1),sh.R,sh.a,max);
  return r?{...r,i,localTime:e.time+v[0]*r.t,localK:v}:null;
 }if(this.a===0""")
edit(14266,'try{return old._enter4.call(this,hit,k,aux);}',"""try{
  if(!this.scaled)return old._enter4.call(this,hit,k,aux);
  const T=PortalScale.local(this.scales[hit.i],hit.localTime),r=old._enter4.call(this,{...hit,p:mul(hit.p,1/T.l)},k,aux);
  r.time=T.t;r.gain=1/T.l;return r;
 }""")
edit(14267,'const self=this,world=this.worldFour;',"""const self=this,world=this.worldFour,i=2*(st.pair||0)+(side>0?1:0),S=PortalScale.common(this.scales[i],t);t=S.t;""")
edit(14267,'try{return old._exit4.call(this,st,t,k,aux,side);}',"""try{
  const r=old._exit4.call(this,st,t,k,aux,side);
  if(this.scaled){
   const tr=setup(this).tracks[i],z=tr.at(t).z;
   const X=add(z,mul(sub([r.time,...r.state.q],z),S.l));r.time=X[0];r.state.q=X.slice(1);r.gain=S.l;
  }return r;
 }""")
# Chart-ruler gauge. k is propagated with the physical affine parameter.
# Aux vectors are in carried units. Recover time-like/spacelike frame norm
# after Weyl transport, avoiding a difference of nearly null momenta.
edit(14302,'const out=(ok,reason=\'\')=>({','''let unit=this.scaled?(input.ruler??1):1;
 if(this.scaled)k=mul(k,unit);
 const carried=this.pulsing&&!aux.some(v=>Math.abs(md(v,v))>.5);
 if(carried){aux=[...aux,[1,0,0,0]];vs.push([1,0,0,0]);}
 const out=(ok,reason='')=>{
   if(this.scaled){
    let gain=1;
    if(this.pulsing){
     const i=aux.findIndex(v=>Math.abs(md(v,v))>.5);
     if(i>=0)gain=Math.sqrt(Math.abs(md(vs[i],vs[i])/md(aux[i],aux[i])));
     if(carried)vs.pop();
     vs=vs.map(v=>mul(v,1/gain));
    }
    unit*=gain;st.ruler=unit;k=mul(k,1/unit);
   }
   return {''')
edit(14302,'ok,reason});const install=r=>{','ok,reason};};const install=r=>{if(r.gain){unit*=r.gain;r.k=mul(r.k,r.gain);}')
edit(14336,'maxEnergyError=Math.max(maxEnergyError,Math.abs(md(k,k)-oldNorm))','if(!this.pulsing)maxEnergyError=Math.max(maxEnergyError,Math.abs(md(k,k)-oldNorm))')
L[14288]="""function temporalStep(p,pair,t,kt){
 if(Math.abs(kt)<1e-15)return Infinity; let h=Infinity;
 for(let i=2*pair;i<2*pair+2;i++){
  const tr=p.tracks[i],s=PortalScale.spec(tr.m);
  if(s.e)h=Math.min(h,.12/(s.om*s.top*Math.abs(kt)));
  if(!tr.active)continue;
  let d=0;if(!tr.loop){const start=PortalScale.local(s,tr.start).t,end=PortalScale.local(s,tr.end).t;
   if(t<start){if(kt<0)continue;d=start-t;}else if(t>end){if(kt>0)continue;d=t-end;}}
  h=Math.min(h,Math.max(d,4*tr.dt/s.top)/Math.abs(kt));
 }return h;
}"""
# Keep the existing spacetime disjointness tests. Use each end's true maximal support.
edit(13095,'S=R+a','S=(R+a)*Math.max(PortalScale.peak(m0),PortalScale.peak(m1))')
for m in ['m0','m1']:edit(13100,'support('+m+',R,a,d)','support('+m+',R*PortalScale.peak('+m+'),a*PortalScale.peak('+m+'),d)')
sub(14565,**{'B=data.tracks[j];':'B=data.tracks[j],ra=r*g.scales[i].top,rb=r*g.scales[j].top;', 'envelopes(A,r)':'envelopes(A,ra)','envelopes(B,r)':'envelopes(B,rb)','P.bounds(t,r)':'P.bounds(t,r*PortalScale.peak(t.m))','radius(A,r)+radius(B,r)':'radius(A,ra)+radius(B,rb)','lo,-1,2*r':'lo,-1,ra+rb','hi,1,2*r':'hi,1,ra+rb'})
edit(14853,'R=params.R,a=params.a','R=params.R*PortalScale.peak(tr.m),a=params.a*PortalScale.peak(tr.m)')
edit(16097,'P.bounds(tr,params.R+params.a+params.R)','P.bounds(tr,(params.R+params.a+params.R)*geometry.scales[i].top)')
edit(16109,'(keys.some(k=>k.w.some(x=>x!==0))?2:0)','(keys.some(k=>k.w.some(x=>x!==0))?2:0)|((geometry.scales[i*2]?.e||geometry.scales[i*2+1]?.e)?4:0)')
