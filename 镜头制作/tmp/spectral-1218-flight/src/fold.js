// The integration atlas cuts the flat part of the spacetime on two cylinders.
// In the drawing we continue a straight ray through those seams. Only a disk
// (or a piece of the non-flat rim) ends a displayed leg.
function foldFlight(g,c,raw,blocks){
 const beta=.6/c,eta=Math.atanh(beta),gamma=Math.cosh(eta);
 const paths=[],groups=[];
 const mixPoint=(a,b,s)=>a.map((x,j)=>x+(b[j]-x)*s);
 // F^n = 2^(-n) boost(n eta) in drawing coordinates (x,y,t).
 function image(p,n){
  if(!n)return p;
  const [x,y,t]=p,v=c*Math.tanh(n*eta),s=2**(-n),a=s*Math.cosh(n*eta);
  return [a*(x-v*t),s*y,a*(t-v*x/(c*c))];
 }
 function face(i,tau,y,z=0){
  if(!i)return [-z,y,tau/c];
  const {l,t}=PortalScale.common(g.scales[1],tau);
  return [-gamma*(l*z+beta*t),l*y,gamma*(t+beta*l*z)/c];
 }
 // One central event specified in the common clock and transverse coordinate.
 function central(i,p){
  if(!i)return [p[2]*c,p[1]];
  const {l,t}=PortalScale.local(g.scales[1],p[2]*c/gamma);
  return [t,p[1]/l];
 }
 let n=0,start=raw[0]?.a,E=0,dir,front=[],from=null;
 function begin(r,a,side,near=[]){
  start=a;from=side;front=near;
  const b=Math.tanh(n*eta),d=Math.cosh(n*eta)*(1+b*r.vx);
  E=r.E+n+Math.log2(d);
  dir=[(r.vx+b)/(1+b*r.vx),r.vy/d,-1/c];
 }
 function finish(b,i,extra={}){
  paths.push([start,b,E,i,{from,front,...extra}]);
 }
 function through(r,i,p,positive){
  const [tau,y]=central(i,p);
  // A copy F^n(A) and F^(n-1)(B) coincide on the constant-ratio
  // interval. Give the two principal planes their usual names.
  const level=n+i,main=level===0||level===1;
  const out=main?1-level:positive?1-i:i;
  const enter=1-out,power=level-enter;
  const b=image(face(enter,tau,y),power),a=face(out,tau,y);
  finish(b,enter,{power,to:out,kind:'face'});
  n=out-i;
  begin(r,a,out);
 }
 for(let j=0;j<raw.length;j++){
  const r=raw[j],{a,b,i,kind}=r,next=raw[j+1];
  if(!j)begin(r,a,null);
  const events=[];
  for(let side=0;side<2;side++){
   const x=a[0]+side*.6*a[2],z=b[0]+side*.6*b[2];
   if((x>0&&z>0)||(x<0&&z<0)||x===z)continue;
   const u=x/(x-z);
   if(u===0&&!(j===0&&side===0&&z<0))continue;
   const p=mixPoint(a,b,u);
   // Earlier, the ray enters a finite throat before reaching its midplane.
   if(p[2]<(side?-6:-12/gamma)||Math.abs(p[1])>=(side?1:2))continue;
   events.push({u,p,side,positive:x>0||x===0&&z<0});
  }
  if(events.length>1)events.sort((a,b)=>a.u-b.u);
  for(const e of events)through(r,e.side,e.p,e.positive);
  const block=blocks.find(q=>q.at===j+1);
  if(block){
   // An optically developed lap may be more than a billion octaves
   // from the observer. Keep its direction, never exponentiate the lap
   // count or connect an arbitrary sample to the next visible leg.
   groups.push({at:paths.length+1,count:block.count});
   if(kind===3)finish(image(b,n),i,{power:n,kind:'rim',gap:true});
   else finish(null,i,{kind:'remote',dir});
   n=0;
   if(next)begin(next,next.a,next.contact);
   continue;
  }
  if(i===undefined){
   // The source at the far end is stationary in the scene chart, even
   // when the plot has developed the exit into another moving frame.
   E=r.E;
   finish(null,undefined,{kind:'open',dir});continue;
  }
  if((kind===1||kind===2||kind===5)&&next){
   // Raw A -> B applies F. The display change is its inverse, so the
   // position and tangent on either side are identical in this chart.
   n+=i?1:-1;
   continue;
  }
  const exit=next?.contact??(1-i);
  if(r.mid&&next&&exit!==i){
   const [tau,y]=r.mid;
   const rear=[image(b,n),...(r.left||[]).map(q=>image(face(i,...q),n))];
   finish(image(face(i,tau,y),n),i,{power:n,to:exit,kind:'throat',rear});
   n=0;
   begin(next,face(exit,tau,y),exit,[...r.right.map(q=>face(exit,...q)),next.a]);
  }else{
   finish(image(b,n),i,{power:n,to:exit,kind:'rim'});
   n=0;
   if(next)begin(next,next.a,exit);
  }
 }
 return {paths,groups};
}
