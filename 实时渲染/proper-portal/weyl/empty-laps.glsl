// Certified empty coaxial cylinder. X -> k B(eta) X between cuts.
// Keep the transverse tangent fixed. In null coordinates one crossing
// multiplies E+dw by exp(-eta), and E-dw follows from the null constraint.
uniform vec2 uMarkerBounds; // radial gap, depth in mouth radii
uniform vec4 uLap; // k, cosh(eta), sinh(eta), eta/log(2)
int advanceLaps(int m,inout int part,inout vec3 q,inout vec3 v,
                inout float t,inout float kt,inout float scale,inout float path,int left){
 vec4 X=mouthLocalEvent(m,vec4(t,q)),K=mouthLocalFour(m,vec4(kt,v));
 float signZ=uCut[m].x,R=uParams.x*uScaleMap[m].x,h=uCut[m].y;
 float k=uLap.x,c=uLap.y,s=uLap.z,trans2=dot(K.yz,K.yz),trans=sqrt(trans2);
 // During these outward laps the boost decreases the energy, while
 // k exp(eta)<1 makes the net gain positive. Leave the first possible
 // threshold crossing to the normal one-cut path.
 if(uTraceRange.x>0.){
  float n=(log2(uTraceRange.x)-log2(scale)-energyExponent)/(-log2(k));
  left=int(min(float(left),max(0.,ceil(n)-1.)));
 }
 float w=signZ*X.w,dw=signZ*K.w,plus=-K.x+dw;
 vec2 r=X.yz;
 // An inward wall crossing can reach the opposite wall of B first.
 if(part==1&&dot(r,K.yz)<0.)return 0;
 int count=0;
 for(int i=0;i<left;i++){
  if(dw<=0.)break;
  // At w=h, T<=0 the next j fixed caps have transverse offsets
  // [h-k^j(h cosh(j eta)+T sinh(j eta))] / sinh(alpha-j eta).
  // Since k exp(eta)<1, k^j sinh(j eta) <= k sinh(eta)(1-k^j)/(1-k).
  // Bound every intervening radius by a convex combination of |r| and
  // kR. No rim, marker or object can then precede any of the j events.
  if(part==2&&dot(r,r)<k*k*R*R&&uFogDistance<=0.&&uDebug!=4){
   float b=(h-k*s*X.x/(1.-k))/(k*R);
   float target=trans*(sqrt(1.+b*b)+b);
   float n=float(left-i);
   if(plus*exp2(-n*uLap.w)<target)n=floor(log2(plus/target)/uLap.w);
   if(n>=2.){
    float e=n*uLap.w,a=exp2(n*log2(k)),up=exp2(n*log2(k)+e),dn=exp2(n*log2(k)-e);
    float U=up*(X.x+h),V=dn*(X.x-h);
    plus*=exp2(-e);
    float minus=trans2/plus;
    dw=.5*(plus-minus);
    float d=(h-.5*(U-V))/dw;
    r=a*r+d*K.yz;X.x=.5*(U+V-d*(plus+minus));w=h;
    count+=int(n);
    break;
   }
  }
  // From a cap or side of A the outgoing ray is above B's cap.
  // Test the complete next chord in A, including both branches of H.
  float nextPlus=plus/(c+s),minus=trans2/nextPlus;
  float vz=.5*(nextPlus-minus),E=.5*(nextPlus+minus);
  if(vz<=0.)break;
  float T=k*(c*X.x+s*w),z=k*(c*w+s*X.x);
  vec2 p=k*r;
  float fixedCap=(h-z)/vz,growing=(h+T-z)/nextPlus,d=max(fixedCap,growing);
  int nextPart=growing>fixedCap?5:2;
  vec2 end=p+d*K.yz;
  if(dot(end,end)>=R*R){
   float b=dot(p,K.yz),gap=R*R-dot(p,p),root=sqrt(b*b+trans2*gap);
   d=b>0.?gap/(b+root):(root-b)/trans2;
   if(z+d*vz<=h)break;
   end=p+d*K.yz;nextPart=1;
  }
  // In B's frame the segment starts at k*w and recedes. It either
  // stays inside the aperture or clears the full marker depth first.
  if(dot(end,end)>k*k*R*R && (w-uMarkerBounds.y*R)*trans+dw*((1.+uMarkerBounds.x)*R+h-length(r))<=0.)break;
  X.x=T-d*E;r=end;w=nextPart==1?z+d*vz:nextPart==2?h:h+X.x;
  path+=d*E;part=nextPart;plus=nextPlus;dw=vz;count++;
 }
 if(count>0){
  float E=.5*(plus+trans2/plus);
  vec4 Y=mouthWorldFour(m,vec4(X.x-mouthClock(m),r,signZ*w));
  q=center(m)+Y.yzw;t=Y.x;kt=-1.;
  v=mouthWorldFour(m,vec4(-E,K.yz,signZ*dw)).yzw/E;
  float e=-float(count)*log2(k);
  scale*=E*exp2(fract(e));energyExponent+=floor(e);
 }
 return count;
}
// A backwards null ray leaving a flat host cap at T <= 0 may intersect
// several shrinking apertures before it can see a rim or an object.
// In guest rest coordinates the two endpoints of the chord lie in r<kR.
// Convexity and the common empty cylinder certify the full segment.
// Normalize the boosted tangent at each cap. Leave exponent rebasing and
// the trace threshold to the shared transport loop.
int expandLaps(int m,inout vec3 q,inout vec3 v,inout float t,inout float scale,
               inout float path,int left){
 vec4 X=mouthLocalEvent(m,vec4(t,q)),K=mouthLocalFour(m,vec4(-1.,v));
 float k=uLap.x,c=uLap.y,s=uLap.z,h=uCut[m].y,signZ=uCut[m].x;
 float R=uParams.x*uScaleMap[m^1].x;
 vec2 r=X.yz;
 float w=signZ*K.w,T=X.x,gain=1.;
 int n=0;
 for(int i=0;i<left;i++){
  if(w>=0.||dot(r,r)>=R*R||scale*gain<1./65536.||stopTrace(scale*gain))break;
  float nextW=c*w+s,nextE=c+s*w;
  if(nextW>=0.)break;
  float d=((k-c)*h+s*T)/nextW;
  if(d>=FAR)break;
  vec2 end=r+d*K.yz;
  if(dot(end,end)>=R*R)break;
  T=(c*T-s*h-d*nextE)/k;
  r=end/k;path+=d;
  K.yz/=nextE;w=nextW/nextE;gain*=nextE*k;n++;
 }
 if(n>0){
  vec4 Y=mouthWorldFour(m,vec4(T-mouthClock(m),r,signZ*h));
  q=center(m)+Y.yzw;t=Y.x;
  v=mouthWorldFour(m,vec4(-1.,K.yz,signZ*w)).yzw;
  scale*=gain;
 }
 return n;
}
