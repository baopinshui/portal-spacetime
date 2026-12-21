// The unfolded outgoing line is (-cosh u,e,sinh u). After j caps the
// axial rapidity is u-j eta; its transverse intercept is
// k^j r + e (a - k^j (a cosh(j eta)+T sinh(j eta)))/sinh(u-j eta).
// This is evaluated at the first rim crossing, never as a colour cutoff.
uniform vec4 uCapFlow;  // host+1, k, eta, slope span
uniform vec4 uCapTube;  // R, a, side offset and sphere radius
uniform vec4 uCapPlaque; // top offset and label half sizes
uniform vec4 uCapOrbit[82];
// The radial line sweeps a marker from high z to low z as the rapidity
// decreases. Find the first slope whose segment can see the marker.
// Both the starting B cap and the next A cap clip its silhouette.
float plaqueSlope(vec2 e,vec2 center,vec2 halfSize,vec2 axis,float h,float ztop,float k){
 vec2 across=vec2(-axis.y,axis.x);
 vec2 d=vec2(dot(e,axis),dot(e,across));
 vec2 q=vec2(dot(center,axis),dot(center,across));
 vec2 inv=mix(vec2(-1.),vec2(1.),greaterThanEqual(d,vec2(0.)))/max(abs(d),vec2(1.e-15));
 vec2 a=(q-halfSize)*inv,b=(q+halfSize)*inv,lo=min(a,b),hi=max(a,b);
 float r=max(lo.x,lo.y);
 return ztop>=h&&r>0.&&r<min(1./k,min(hi.x,hi.y))?min(ztop,h/k)/r:0.;
}
float markerSlope(int m,vec2 axis,float h,float k){
 int j=m^1;
 vec2 e=glueFour(j,glueFour(m,vec4(0.,axis,0.),true),false).yz;
 float first=0.;
 if(uCapTube.z>0.){
  float d=1.+uCapTube.z+h,x=d*abs(e.x),r2=uCapTube.w*uCapTube.w-d*d*e.y*e.y;
  if(r2>h*h){
   float lo=x-sqrt(r2-h*h),top=h/k;
   float r=max(lo,min(1./k,(x*x-r2)/x));
   if(r2>top*top)r=min(r,x-sqrt(r2-top*top));
   if(lo<1./k)first=min(top,sqrt(max(0.,r2-(x-r)*(x-r))))/r;
  }
 }
 if(uCapPlaque.x>0.&&e.y>0.&&abs(e.x)<uCapPlaque.y){
  vec2 origin=vec2(0.,1.+uCapPlaque.x+h);
  first=max(first,plaqueSlope(e,origin,uCapPlaque.yz,vec2(1.,0.),h,.24*uCapPlaque.w,k));
  float side=uCut[j].x;
  if(h/k>.24*uCapPlaque.w)for(int i=0;i<(j==0?3:10);i++){
   int idx=i+(j==0?0:3);
   vec4 bar=obj(uObjectCount,idx)*(uCapPlaque.y/.19);
   vec2 f=vec2(side,1.),ax=obj(uObjectCount+1,idx).xy*f;
   first=max(first,plaqueSlope(e,origin+bar.xy*f,bar.zw,ax,h,uCapPlaque.w,k));
  }
 }
 return first;
}
// Resolve the first shallow outward arcs even before the contracted ray
// reaches the interpolation curve. Use the same pole-free variable as
// returnFlow. The small difference in direction is accumulated directly.
vec4 grazingReturn(vec4 X,float s,float z,float a,float R,float k,float eta){
 float h=a*(2./3.141592653589793),J=(a-h*sin((a-z)/h))/sqrt(1.+s*s);
 float phi=atan(s),span=acos(J/a)-phi;
 vec4 c=cos(phi+span*vec4(.069431844,.330009478,.669990522,.930568156));
 vec4 b=J/(c*c),d=(a-J/c)/h,v=sqrt(1.-d*d);
 vec4 w=(span*vec4(.173927423,.326072577,.326072577,.173927423))/v;
 float bend=dot(w,d*d/(1.+v)),t=X.x-dot(w,b);
 float u=tan(bend),p=(s-u)/(1.+s*u),g=sqrt(1.+p*p);
 float sh=sinh(eta),ch=cosh(eta),s1=p*ch-g*sh;
 float Z=a*cos(span+bend),dr=R-k*(R+a*sin(span+bend));
 return vec4(s1,k*(ch*Z+sh*t)+dr*s1,k*(ch*t+sh*Z)-dr*(ch*g-sh*p),log2(ch-sh*p/g));
}
bool advanceReturn(int m,inout int part,inout vec3 q,inout vec3 v,inout float T,inout float scale){
 if(uCapFlow.x!=float(m+1)||uTraceRange.x>0.||uRayMix!=0.||uFogDistance>0.||uDebug==4)return false;
 if((part!=2&&part!=3)||T>0.)return false;
 float R=uCapTube.x,a=uCapTube.y,k=uCapFlow.y,eta=uCapFlow.z,h=a/R,sg=uCut[m].x;
 vec4 X=mouthLocalEvent(m,vec4(T,q)),K=mouthLocalFour(m,vec4(-1.,v));
 float tr=length(K.yz);
 if(X.x< -6.*R||!(tr>0.))return false;
 vec2 e=K.yz/tr;
 float s=sg*K.w/tr;
 // The first straight laps must also clear the projection of the small
 // mouth's markers. The bound on the transverse intercept shrinks as k^j.
 if(uCapTube.z+uCapPlaque.x>0.&&part==2){
  float crossRay=abs(e.x*X.z-e.y*X.y)/R;
  if(crossRay>1.e-6||abs(a-s*length(X.yz))>1.e-5*R||dot(e,X.yz)<0.)return false;
  float first=markerSlope(m,e,h,k);
  if(first>h){
   if(s<=first+eta*96./(1.-k))return false;
   float count=ceil((asinh(s)-asinh(first))/eta);
   float l=-count*log2(k);
   vec4 Y=mouthWorldFour(m,vec4(-a*sqrt(1.+first*first)/first-mouthClock(m),a*e/first,sg*a));
   q=center(m)+Y.yzw;T=Y.x;
   v=mouthWorldFour(m,vec4(-1.,vec3(e,sg*first)/sqrt(1.+first*first))).yzw;
   scale*=tr*sqrt(1.+first*first)*exp2(fract(l));energyExponent+=floor(l);
   return true;
  }
 }
 float n=0.,remaining=0.;vec4 U;
 if(part==2){
  // k^j j/(1-k^j) <= k/(1-k). The first half of the run stays
  // strictly in the aperture, the second half has a sub-ulp intercept.
  if(s<=h+eta*96./(1.-k))return false;
  float turns=(asinh(s)-asinh(h))/eta;
  n=ceil(turns);
  remaining=uCapOrbit[0].x-(n-turns);
 }else{
  float x=64.*(h-s)/uCapFlow.w;
  if(length(X.yz-R*e)>2.e-5*R)return false;
  if(x>=0.&&x<64.){
   int i=int(x);float f=fract(x);
   vec4 p=uCapOrbit[i],b=uCapOrbit[i+1];
   vec2 ref=mix(p.zw,b.zw,f);
   if(abs(X.x-ref.y)<=1.e-5*R&&abs(sg*X.w-ref.x)<=2.e-5*a)
    remaining=mix(p.x,b.x,f*f*(3.-2.*f))+f*(1.-f)*((1.-f)*p.y-f*b.y);
  }
  if(remaining<4.){
   if(abs(s-h)>.05*h||sg*X.w<.97*a||sg*X.w>=a)return false;
   U=grazingReturn(X,s,sg*X.w,a,R,k,eta);
   if(!(U.y<a&&U.y>.9*a))return false;
   n=1.;remaining=0.;
  }
 }
 // Interpolate between adjacent returns on the same meridian. The
 // terminal arc is still far from the turn. The ordinary integrator
 // resolves the subsequent rim and all later entrances and exits.
 if(remaining>0.){
  float f=16.*fract(remaining);
  int b=65+int(f);
  U=mix(uCapOrbit[b],uCapOrbit[b+1],fract(f));
 }
 vec4 Y=mouthWorldFour(m,vec4(U.z-mouthClock(m),R*e,sg*U.y));
 q=center(m)+Y.yzw;T=Y.x;
 v=mouthWorldFour(m,vec4(-1.,vec3(e,sg*U.x)/sqrt(1.+U.x*U.x))).yzw;
 float l=-(n+floor(remaining))*log2(k);
 if(part==2)scale*=tr*sqrt(1.+h*h);
 scale*=exp2(fract(l)+U.w);energyExponent+=floor(l);
 part=3;
 return true;
}
