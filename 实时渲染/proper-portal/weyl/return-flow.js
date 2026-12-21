// Meridional section of a contracting coaxial pair. All lengths are in
// host metres. State is a ray arriving at the inner wall r=R, z>0.
// For a positive radial slope p=tan(psi), J=B cos(psi) is conserved.
// Change variable from sigma to psi, so d(theta)=d(psi)/B'(sigma).
// Integrate only the bending d(theta)-d(psi). The apparent grazing pole
// is absent and the integrand vanishes quadratically at the outer edge.
function returnFlow(R,a,h,k,eta){
 const m=a/R,sh=Math.sinh(eta),ch=Math.cosh(eta),g=Math.hypot(1,m);
 const start=[m,a,-R*g,0];
 const q=[.019855071751232,.101666761293187,.237233795041836,.408282678752175,.591717321247825,.762766204958164,.898333238706813,.980144928248768];
 const w=[.050614268145188,.111190517226687,.156853322938944,.181341891689181,.181341891689181,.156853322938944,.111190517226687,.050614268145188];
 function step([p,z,T,logE]){
  const phi=Math.atan(p),J=(a-h*Math.sin((a-z)/h))*Math.cos(phi);
  const span=Math.acos(J/a)-phi;
  let bend=0,length=0;
  for(let i=0;i<8;i++){
   const c=Math.cos(phi+q[i]*span),d=(a-J/c)/h,v=Math.sqrt((1-d)*(1+d));
   bend+=w[i]*d*d/(v*(1+v));length+=w[i]/(v*c*c);
  }
  bend*=span;length*=J*span;
  const angle=span+bend,psi=phi-bend,t=T-length,Z=a*Math.cos(angle);
  const r=k*(R+a*Math.sin(angle)),W=k*(ch*Z+sh*t);
  const trans=Math.cos(psi),speed=ch-sh*Math.sin(psi),s=(ch*Math.sin(psi)-sh)/trans;
  return [s,W+(R-r)*s,k*(ch*t+sh*Z)-(R-r)*speed/trans,logE+Math.log2(speed)];
 }
 // One reference orbit suffices: transverse offsets are contracted by
 // k^j. Store the continuous lap index against the descending slope.
 const orbit=[start];
 if(!(k>0&&k<1&&eta>0&&eta<1e-5&&a>0&&h>0&&Math.abs(Math.PI*h-2*a)<1e-8*a&&k*(R+a)<R))return null;
 for(let i=0;i<65536;i++){
  const x=orbit[i];
  if(x[1]<a-.016*Math.min(a,h)||x[0]<=0)break;
  const y=step(x);
  if(!(y[0]<x[0]&&y[1]<x[1]&&y.every(Number.isFinite)))return null;
  orbit.push(y);
 }
 const N=orbit.length-3;
 if(N<48||orbit.length>=65536||orbit[N][0]<.8*m||orbit[N][1]<.94*a)return null;
 const span=m-orbit[N][0],bins=64,tab=[];
 let j=0;
 for(let i=0;i<=bins;i++){
  const s=m-i*span/bins;
  while(j<N&&orbit[j+1][0]>s)j++;
  const x=orbit[j],y=orbit[j+1],f=(x[0]-s)/(x[0]-y[0]);
  const u=j?orbit[j-1][0]:2*m-y[0],v=orbit[j+2][0];
  const d=.5*((u-y[0])*(1-f)+(x[0]-v)*f);
  tab.push(N-j-f,-span/(bins*d),x[1]+f*(y[1]-x[1]),x[2]+f*(y[2]-x[2]));
 }
 // Continue the 16 phase intervals together up to the last shallow
 // meridional arc. Leave any turn or other exit to the original solver.
 const [A,B,C,D]=orbit.slice(N-2,N+2);
 let phase=Array.from({length:17},(_,i)=>{
  const f=1-i/16;
  return B.map((b,j)=>b+.5*f*(C[j]-A[j]+f*(2*A[j]-5*b+4*C[j]-D[j]+f*(3*(b-C[j])+D[j]-A[j]))));
 });
 let extra=0;
 for(;extra<128;extra++){
  const next=phase.map(step);
  if(!next.every(v=>v[1]>.87*a&&v[0]>.8*m&&v.every(Number.isFinite)))break;
  phase=next;
 }
 for(let i=0;i<=bins;i++)tab[4*i]+=extra;
 tab.push(...phase.flat());
 return {tab,span,N,orbit,phase,extra};
}

