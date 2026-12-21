// Local charts of a self-passage, after the meeting. A lift is specified
// by an axial offset, a similarity, the matched A clock and its time unit.
// The two holonomies are dilation and timelike translation respectively.
const PortalDevelopment=(()=>{
 const {add,sub,mul,dot,norm}=ProperPortal;
 const smooth=u=>u*u*u*(10+u*(-15+6*u));
 function ramp(x,w){
  if(x<=0)return 0;
  if(x>=w)return x-w/2;
  const u=x/w;return w*u**4*(2.5+u*(-3+u));
 }
 function prepare(g){
  const [A,B]=g.mouths,d=B?.development;
  if(!d||d.enabled===false)return null;
  const r=g.scales[0].b,k=r/g.scales[1].b,D=norm(sub(B.center,A.center));
  if(g.mouths.length!==2||g.pulsing||ProperPortal.movingMouths(g.mouths)||g.h===0||
    g.mouths.some(m=>norm(m.velocity||[0,0,0])>0)||!(k>1&&D>2*g.a*r&&d.travel>0&&
     d.growth>d.travel&&d.duration>0&&(d.delay===0||d.delay>d.growth+d.duration))||
    ![k,d.delay,d.duration,d.growth,d.travel,D].every(Number.isFinite))
   throw Error('自穿展开需要一对静止参考门，B 小于 A。可先退出展开再编辑原门。');
  const axis=mul(sub(B.center,A.center),1/D);
  if(dot(axis,A.basis[2])<1-1e-9||dot(axis,B.basis[2])>-1+1e-9)
   throw Error('展开轴必须与两门法向一致。请先退出展开。');
  const {growth:start,duration:w,delay,travel}=d,c=B.unitC||1;
  const lag=delay?delay+(k-1)*(start+w/2):0;
  const clock=s=>k*s-(k-1)*ramp(s-start,w)-lag;
  function ratio(s){
   return s<=start?1/k:s>=start+w?1:1/(k-(k-1)*smooth((s-start)/w));
  }
  // Inverse of the integrated scale. Outside the ramp this is affine.
  // Inside, interpolate the inverse from its exact values and derivatives.
  function inverse(t){
   const y=t+lag-k*start;
   if(y<=0)return (t+lag)/k;
   if(y>=(k+1)*w/2)return t+lag-(k-1)*(start+w/2);
   let lo=0,hi=2048;
   while(hi-lo>1){const j=(hi+lo)>>1;if(clock(start+w*j/2048)<=t)lo=j;else hi=j;}
   const a=start+w*lo/2048,b=start+w*hi/2048,x=clock(a),h=clock(b)-x,u=(t-x)/h;
   return a+(b-a)*u*u*(3-2*u)+h*u*(1-u)*((1-u)*ratio(a)-u*ratio(b));
  }
  const gap=s=>s>=travel?D:D*(1-ramp(5.4*(1-s/travel),.95)/4.925);
  function lift(T,n){
   const f=delay?1:k**n,s=delay?T+n*delay:T/f;
   let x=0;
   if(delay)x=n*D-gap(s);
   else if(n>1)for(let j=1;j<n;j++){const h=k**j;x+=h*gap(T/h);}
   else for(let j=n;j<=0;j++){const h=k**j;x-=h*gap(T/h);}
   return {x,l:r*f*ratio(s),epoch:clock(s),f,n};
  }
  function rows(T){
   const out=[];
   if(delay){
    const n=-Math.floor(T/delay);
    out.push(lift(T,n),lift(T,n+1));
   }else{
    // Same finite optical extent as the film. Neighboring charts become
    // distinct only when their finite layers have separated.
    for(let n=-16;n<=16;n++){
     if(n>1&&gap(T/k**(n-1))<g.a*r*(1+1/k))break;
     out.push(lift(T,n));
    }
   }
   return out;
  }
  function origin(o){return add(A.center,mul(axis,o.x));}
  function contains(st,t){
   if(st.lift?.outside)return PortalPassage.removed(g,0,st.q,t,g.localPoint(0,st.q,t));
   const T=t/c,list=rows(T);
   if(delay){
    const n=1+Math.round(dot(sub(st.q,A.center),axis)/D);
    if(n>list[1].n)list.push(lift(T,n));
   }
   return list.some(o=>{
    const q=sub(st.q,origin(o)),z=dot(q,axis),rad=norm(sub(q,mul(axis,z)));
    return Math.hypot(Math.max(0,rad-g.R*o.l),z)<g.a*o.l-g.eps;
   });
  }
  function hit(st,t,v,limit){
   if(st.lift?.outside)return g.intersectMouth4(0,st.q,t,v,limit);
   const T=t/c,list=rows(T),V=v.slice(1),dir=B.basis.map(e=>dot(e,V));
   let best=null;
   function test(o){
    const q=sub(st.q,origin(o)),p=B.basis.map(e=>dot(e,q));
    const h=PortalMotion.discHit(p,dir,g.R*o.l,g.a*o.l,best?.t??limit);
    if(h&&(!best||h.t<best.t)){
     const u=lift(T+v[0]*h.t/c,o.n);
     best={...h,i:1,p:mul(h.p,g.scales[1].b/o.l),localTime:u.epoch*c/k,
      scale:g.scales[1].b/o.l,n:o.n};
    }
   }
   if(delay){
    test(list[0]);
    const o=list[1],x=dot(sub(st.q,A.center),axis),dx=dot(V,axis)*limit;
    const a=Math.max(0,Math.ceil((x+Math.min(0,dx)-g.a*r-o.x)/D));
    const b=Math.floor((x+Math.max(0,dx)+g.a*r-o.x)/D);
    for(let j=a;j<=b;j++)test(lift(T,o.n+(dx>=0?j:a+b-j)));
   }else for(const o of list)test(o);
   return best;
  }
  function exit(result,t,side,n){
   result.state.lift={outside:side<0,n};
   if(side<0)return;
   const s=inverse(t*r/c),T=delay?s-n*delay:s*k**n,o=lift(T,n);
   const b=g.scales[1].b;
   result.state.q=add(origin(o),mul(sub(result.state.q,B.center),o.l/b));
   result.time=T*c;result.gain=o.l;
  }
  return {rows,lift,axis,delay,D,hit,exit,origin,clock,inverse,c,r,k,contains};
 }
 return {prepare};
})();
globalThis.PortalDevelopment=PortalDevelopment;
