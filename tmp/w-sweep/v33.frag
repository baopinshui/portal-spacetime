#version 300 es
precision highp float;
uniform float uInvC,uEpochSeconds;
precision highp int;
out vec4 outColor;
uniform vec2 uResolution;
uniform vec2 uViewOrigin;
uniform vec3 uParams; // R,a,h ; c=1, x^0=ct
uniform vec3 uCenters[16];
uniform mat3 uBases[16];
uniform int uMouthCount,uCamPair;
int rayPair;
uniform vec2 uGluing[8];
 // local-to-world, columns ex,ey,ez
uniform mat3 uCamRest; // tetrad axes after inverse canonical boost, for stable high-gamma projection
uniform int uCamChart,uBudget,uDebug,uRootSteps;
uniform vec3 uCamQ;
uniform vec3 uCamDev; // k0, initial phi, signed side when chart 12-15
uniform vec4 uCamU,uCamRight,uCamUp,uCamForward; // time first; STATIC orthonormal components
uniform float uTanHalfFov,uStep,uGround,uSceneScale,uTint,uExposure,uFogDistance;
uniform bool uDoppler,uColorShift;
uniform vec2 uBrightnessRange;
const float PI=3.14159265358979323846;
const float HALFPI=1.57079632679489661923;
const float FAR=1.e19;

uniform vec3 uVelocities[16];uniform float uClocks[16];
float mouthUnresolvedDistance=FAR;
const int uCurveQuery=0;
bool finite1(float x){return !(isnan(x)||isinf(x));}
float safeLength(vec3 v){return sqrt(max(dot(v,v),1.e-30));}
vec3 unit(vec3 v){return v/safeLength(v);}
float epsGeo(){return 2.e-6*min(uParams.x,min(uParams.y,uParams.z));}
vec3 center(int m){return uCenters[m];}
mat3 basis(int m){return uBases[m];}
float kappa(int m){return m%2==0?-1.:1.;}
vec3 mouthVelocity(int m){return uVelocities[m];}
float mouthClock(int m){return uClocks[m];}
vec4 boost4(vec4 X,vec3 velocity){
  float g=inversesqrt(1.-dot(velocity,velocity)),d=dot(velocity,X.yzw);
  return vec4(g*(X.x+d),X.yzw+(g*g/(g+1.)*d+g*X.x)*velocity);
}
vec4 mouthLocalFour(int m,vec4 K){
  vec4 k=boost4(K,-mouthVelocity(m));
  return vec4(k.x,transpose(basis(m))*k.yzw);
}
vec4 mouthWorldFour(int m,vec4 K){return boost4(vec4(K.x,basis(m)*K.yzw),mouthVelocity(m));}
vec4 mouthLocalEvent(int m,vec4 X){
  vec4 x=mouthLocalFour(m,vec4(X.x,X.yzw-center(m)));
  x.x+=mouthClock(m);return x;
}
vec4 glueFour(int m,vec4 V,bool inverseMap){
  if(m%2==0)return V;
  vec2 g=uGluing[m/2];float c=cos(g.x),s=sin(g.x),e=g.y;vec2 xy=V.yz;
  V.yz=inverseMap?vec2(e*(c*xy.x+s*xy.y),-s*xy.x+c*xy.y):vec2(c*e*xy.x-s*xy.y,s*e*xy.x+c*xy.y);
  return V;
}
void externalToThroat4(inout int chart,inout vec3 q,inout vec3 v,
  inout float rayTime,inout float rayDT,inout float rayScale,int m){
  rayPair=m/2;
  vec4 local=mouthLocalEvent(m,vec4(rayTime,q)), tangent=mouthLocalFour(m,vec4(rayDT,v));vec4 X=glueFour(m,local,true),K=glueFour(m,tangent,true);
  vec3 x=X.yzw;float speed=length(K.yzw),rho=length(x.xy),kap=kappa(m),L=HALFPI*uParams.z;
  rayTime=X.x;rayDT=K.x/speed;rayScale*=speed;v=K.yzw/speed;
  if(rho<=uParams.x*(1.+2.e-6)){
    float sig=uParams.y==0.?-sign(v.z):(x.z>=0.?1.:-1.);chart=sig>0.?1:2;
    q=vec3(x.xy,kap*L);v=vec3(v.xy,kap*sig*v.z);
  }else{
    float phi=atan(x.y,x.x),beta=atan(x.z,rho-uParams.x);
    vec3 er=vec3(cos(phi),sin(phi),0.),ef=vec3(-sin(phi),cos(phi),0.);
    vec3 no=cos(beta)*er+vec3(0.,0.,sin(beta)),eb=-sin(beta)*er+vec3(0.,0.,cos(beta));
    q=vec3(kap*L,beta,phi);v=vec3(kap*dot(v,no),dot(v,eb),dot(v,ef));chart=3;
  }
}
void throatToExternal4(inout int chart,inout vec3 q,inout vec3 v,
  inout float rayTime,inout float rayDT,inout float rayScale,int m){
  m+=2*rayPair;float kap=kappa(m),B=uParams.y;vec3 x,w;
  if(chart==3){
    float cb=cos(q.y),sb=sin(q.y),cp=cos(q.z),sp=sin(q.z);
    vec3 er=vec3(cp,sp,0.),ef=vec3(-sp,cp,0.),no=cb*er+vec3(0.,0.,sb),eb=-sb*er+vec3(0.,0.,cb);
    x=(uParams.x+B*cb)*er+vec3(0.,0.,B*sb);w=kap*v.x*no+v.y*eb+v.z*ef;
  }else{float sig=chart==1?1.:-1.;x=vec3(q.xy,sig*B);w=vec3(v.xy,kap*sig*v.z);}
  vec4 X=vec4(rayTime,center(m))+mouthWorldFour(m,glueFour(m,vec4(0.,x),false)),K=mouthWorldFour(m,glueFour(m,vec4(rayDT,w),false));
  float speed=length(K.yzw);q=X.yzw;rayTime=X.x;rayDT=K.x/speed;v=K.yzw/speed;rayScale*=speed;chart=0;
}
float diskF(vec3 x){
  float dr=max(length(x.xy)-uParams.x,0.);
  return length(vec2(dr,x.z))-(uParams.y);
}
vec3 diskN(vec3 x){
  float rho=length(x.xy),dr=max(rho-uParams.x,0.);
  return unit(vec3(x.xy*(dr/max(rho,1.e-20)),x.z));
}
bool boxInterval(vec3 p,vec3 v,vec3 bounds,out float lo,out float hi){
  lo=0.;hi=FAR;
  for(int j=0;j<3;j++){
    if(abs(v[j])<1.e-10){if(abs(p[j])>bounds[j])return false;}
    else{float a=(-bounds[j]-p[j])/v[j],b=(bounds[j]-p[j])/v[j];
      lo=max(lo,min(a,b));hi=min(hi,max(a,b));}
  }
  return hi>=lo && hi>epsGeo();
}
float mouthCbrt(float x){return sign(x)*pow(abs(x),1./3.);}
int mouthQuadratic(float b,float c,out vec2 roots){
  roots=vec2(FAR);float D=b*b-4.*c;
  float tol=1.5e-6*(b*b+abs(4.*c)+1.e-25);
  if(D < -tol)return 0;
  float sd=sqrt(max(D,0.)),q=-.5*(b+(b>=0.?sd:-sd));
  if(q==0.){roots=vec2(-.5*b);return 1;}
  roots=vec2(q,c/q);return 2;
}
float mouthCubicLargest(float a,float b,float c){
  float p=b-a*a/3.,q=(2.*a*a*a)/27.-a*b/3.+c;
  float Q=.25*q*q,P=p*p*p/27.,D=Q+P;
  float tol=1.5e-6*(abs(Q)+abs(P)+1.e-25);
  if(p<0. && D<=tol){
    float rad=sqrt(-p/3.);
    float ang=acos(clamp(-.5*q/(rad*rad*rad),-1.,1.))/3.;
    return 2.*rad*cos(ang)-a/3.;
  }
  float sd=sqrt(max(D,0.)),halfQ=-.5*q;
  float u=mouthCbrt(halfQ+(halfQ>=0.?sd:-sd));
  float v=abs(u)>1.e-18?-p/(3.*u):0.;
  return u+v-a/3.;
}
vec4 pmQuartic(float a,float b,float c,float e){
 float a2=a*a,p=b-.375*a2,q=c-.5*a*b+.125*a2*a;
 float r=e-.25*a*c+.0625*a2*b-.01171875*a2*a2,shift=.25*a;
 vec4 result=vec4(FAR);vec2 roots;
 if(abs(q)<1.e-12){if(mouthQuadratic(p,r,roots)>0){if(roots.x>=0.)result.xy=vec2(sqrt(roots.x),-sqrt(roots.x))-shift;if(roots.y>=0.)result.zw=vec2(sqrt(roots.y),-sqrt(roots.y))-shift;}return result;}
 float y=mouthCubicLargest(2.*p,p*p-4.*r,-q*q);
 float m,ratio;
 if(r<0.){
  // Two real roots: the resolvent's real root can be O(q^2), while
  // Cardano subtracts O(1) terms. Do not divide q by that damaged sqrt(y).
  // y*((p+y)^2-4r)=q^2 gives the same Ferrari factors without cancellation.
  // Here -4r>0, so the denominator is a sum of nonnegative quantities.
  ratio=sign(q)*sqrt((p+max(y,0.))*(p+max(y,0.))-4.*r);
  m=q/ratio;y=m*m;
 }else{
  if(!(y>0.))return result;
  m=sqrt(y);ratio=q/m;
 }
 if(mouthQuadratic(m,.5*(p+y-ratio),roots)>0)result.xy=roots-shift;
 if(mouthQuadratic(-m,.5*(p+y+ratio),roots)>0)result.zw=roots-shift;
 return result;
}
float mouthHitLocal(vec3 p,vec3 v,float cutoff){
  float speed=length(v);if(!(speed>1.e-16)||!finite1(speed))return FAR;
  vec3 d=v/speed;float B=uParams.y,R=uParams.x,S=R+B,lo,hi;
  if(!boxInterval(p,d,vec3(S,S,B),lo,hi))return FAR;
  hi=min(hi,cutoff*speed);if(hi<lo)return FAR;
  float radialSpeed2=dot(d.xy,d.xy);
  if(radialSpeed2>1.e-20){
    float radialSpeed=sqrt(radialSpeed2),cross2=p.x*d.y-p.y*d.x;
    float miss=abs(cross2)/radialSpeed,disc=radialSpeed2*(S-miss)*(S+miss);
    if(disc<0.)return FAR;
    float along=dot(p.xy,d.xy),sd=sqrt(max(disc,0.));
    lo=max(lo,(-along-sd)/radialSpeed2);hi=min(hi,(-along+sd)/radialSpeed2);
    if(hi<lo)return FAR;
  }
  float ep=max(epsGeo(),2.e-7*S),f0=diskF(p);
  if(f0<ep&&dot(diskN(p),d)>=-1.e-7)return FAR;
  // The two planar faces have exact intersections and are checked first.
  if(abs(d.z)>1.e-20){
    float planeT=((d.z<0.?B:-B)-p.z)/d.z;
    vec3 hit=p+planeT*d;
    if(planeT>=-ep&&planeT<=hi&&dot(hit.xy,hit.xy)<=R*R)
      return max(planeT,0.)/speed;
  }
  // Anchor in the already clipped slab before the closest-approach shift.
  // This avoids forming quartic coefficients from a distant world origin.
  vec3 pLo=p+lo*d;
  float shift=-dot(pLo,d),origin=lo+shift;
  vec3 closest=pLo+shift*d;
  if(dot(closest,closest)>S*S*(1.+1.e-6))return FAR;
  if(diskF(pLo)<=ep&&dot(diskN(pLo),d)<0.)return lo/speed;
  // Exact axial and horizontal cases avoid thin-torus cancellation entirely.
  if(d.z==0.){
    float r2=B*B-p.z*p.z;if(r2<0.)return FAR;
    float radius=R+sqrt(max(r2,0.));
    float along=dot(p.xy,d.xy),perp=p.x*d.y-p.y*d.x;
    float D=(radius-abs(perp))*(radius+abs(perp));if(D<0.)return FAR;
    float hit=-along-sqrt(max(D,0.));
    return hit>=-ep&&hit<=hi?max(hit,0.)/speed:FAR;
  }
  if(dot(d.xy,d.xy)==0.){
    float dr=max(length(p.xy)-R,0.),z2=(B-dr)*(B+dr);if(z2<0.)return FAR;
    float hit=((d.z<0.?1.:-1.)*sqrt(max(z2,0.))-p.z)/d.z;
    return hit>=-ep&&hit<=hi?max(hit,0.)/speed:FAR;
  }
  // Closest-approach origin and unit-sized coefficients keep the compact
  // factorization well conditioned. Factor the constant geometrically rather
  // than subtracting two fourth powers (the thin-rim cancellation).
  vec3 z=closest/S;float rr=R/S,aa=B/S,vv=dot(d,d),zd=dot(z,d);
  float A=dot(z,z)+rr*rr-aa*aa,rho=length(z.xy);
  float qa=4.*zd/vv,qb=(2.*A*vv+4.*zd*zd-4.*rr*rr*dot(d.xy,d.xy))/(vv*vv);
  float qc=(4.*zd*A-8.*rr*rr*dot(z.xy,d.xy))/(vv*vv);
  float qe=(((rho-rr)*(rho-rr)+z.z*z.z-aa*aa)*((rho+rr)*(rho+rr)+z.z*z.z-aa*aa))/(vv*vv);
  vec4 roots=pmQuartic(qa,qb,qc,qe);
  float best=FAR,span=max(hi-lo,ep);
  // An algebraic osculating cross-section supplies two additional seeds at
  // the exact enclosing-cylinder entry. This resolves nearly coincident
  // thin-rim roots when single-precision Ferrari radicals coalesce.
  float seedR=length(pLo.xy),seedDr=seedR-R;
  float seedRp=dot(pLo.xy,d.xy)/max(seedR,1.e-30);
  float seedRpp=(radialSpeed2-seedRp*seedRp)/max(seedR,1.e-30);
  float seedA=seedRp*seedRp+seedDr*seedRpp+d.z*d.z;
  float seedB=2.*(seedDr*seedRp+pLo.z*d.z);
  float seedOrigin=seedA>1.e-20?clamp(-.5*seedB/seedA,0.,span):0.;
  vec3 seedPoint=pLo+seedOrigin*d;
  seedR=length(seedPoint.xy);seedDr=seedR-R;
  seedRp=dot(seedPoint.xy,d.xy)/max(seedR,1.e-30);
  seedRpp=(radialSpeed2-seedRp*seedRp)/max(seedR,1.e-30);
  seedA=seedRp*seedRp+seedDr*seedRpp+d.z*d.z;
  seedB=2.*(seedDr*seedRp+seedPoint.z*d.z);
  float seedC=seedDr*seedDr+seedPoint.z*seedPoint.z-B*B;vec2 seed=vec2(FAR);
  if(seedA>1.e-20)mouthQuadratic(seedB/seedA,seedC/seedA,seed);
  float minimumOffset=seedA>1.e-20?clamp(seedOrigin-.5*seedB/seedA,0.,span):seedOrigin;
  // Refine the convex minimum, not the nearly double intersection root.
  // Its supporting line certifies a miss over the entire clipped interval.
  for(int j=0;j<2;j++){
    vec3 q=pLo+minimumOffset*d;float r=length(q.xy),dr=max(r-R,0.);
    float rp=dot(q.xy,d.xy)/max(r,1.e-30),rpp=(radialSpeed2-rp*rp)/max(r,1.e-30);
    float curvature=(r>R?rp*rp+dr*rpp:0.)+d.z*d.z;
    if(curvature>1.e-20)minimumOffset=clamp(minimumOffset-(dr*rp+q.z*d.z)/curvature,0.,span);
  }
  vec3 minimumPoint=pLo+minimumOffset*d;
  float minimumDr=max(length(minimumPoint.xy)-R,0.);
  float minimumF=minimumDr*minimumDr+minimumPoint.z*minimumPoint.z-B*B;
  float minimumSlope=dot(diskN(minimumPoint),d);
  float supportMinimum=diskF(minimumPoint)+min(-minimumOffset*minimumSlope,(span-minimumOffset)*minimumSlope);
  if(supportMinimum>2.e-7*S)return FAR;
  // A clipped endpoint is not a grazing minimum. In particular, rays just
  // leaving this convex mouth can start within roundoff of its boundary.
  // Only a forward, interior minimum can hide an unresolved entry/exit pair.
  bool grazingCandidate=minimumOffset>ep && minimumOffset<span-ep
    && abs(minimumF)<=2.e-6*S*B;
  for(int j=0;j<6;j++){
    float x=j<4?roots[min(j,3)]:0.;
    float t=j<4?origin+S*x:lo+seedOrigin+seed[clamp(j-4,0,1)];
    if(!finite1(t)||abs(t)>.5*FAR)continue;
    if(t<lo-.02*span-ep||t>hi+.02*span+ep)continue;
    // Two local Newton polishes on the exact geometric boundary;
    // candidates are algebraic quartic roots or algebraic quadratic seeds.
    // Every accepted result is checked against the original outer torus.
    for(int polish=0;polish<2;polish++){
      vec3 q=pLo+(t-lo)*d;float rh=length(q.xy),dr=rh-R;
      float f=dr*dr+q.z*q.z-B*B;
      float df=2.*(dr*dot(q.xy,d.xy)/max(rh,1.e-30)+q.z*d.z);
      if(abs(df)>1.e-12*S){float correction=f/df;if(abs(correction)<=.25*span)t-=correction;}
    }
    if(t<lo-ep||t>hi+ep||t>=best)continue;
    vec3 q=pLo+(t-lo)*d;float rh=length(q.xy),dr=rh-R;
    float f=dr*dr+q.z*q.z-B*B;
    float tolerance=max(2.*ep*max(B,abs(dr)),2.e-6*B*B);
    if(rh<R-ep||abs(f)>tolerance)continue;
    float entering=dr*dot(q.xy,d.xy)/max(rh,1.e-30)+q.z*d.z;
    if(entering>=-1.e-9*B)continue;
    best=max(t,0.);
  }
  // A verified entering root resolves this mouth. Do not let the preliminary
  // near-tangent estimate override it, or place uncertainty at the box entry
  // (which can incorrectly occlude an object before the actual tangent).
  if(best<.5*FAR)return best/speed;
  if(grazingCandidate)
    mouthUnresolvedDistance=min(mouthUnresolvedDistance,(lo+minimumOffset)/speed);
  return FAR;
}
float mouthHit(vec3 worldP,vec3 worldV,float rayTime,float rayDT,int m,float cutoff){return mouthHitLocal(mouthLocalEvent(m,vec4(rayTime,worldP)).yzw,mouthLocalFour(m,vec4(rayDT,worldV)).yzw,cutoff);}
vec3 pgStaticScale(vec3 q){float b=uParams.y-uParams.z*cos(q.x/uParams.z);return vec3(1.,b,uParams.x+b*cos(q.y));}
vec3 pgStaticUnitScale(vec3 q){float b=uParams.y/uParams.z-cos(q.x);return vec3(1.,b,uParams.x+uParams.z*b*cos(q.y));}
vec4 pgOffsetTrig(vec2 delta,vec4 base){
 vec2 x=delta,t=x*x,s,c;
 // Angle addition reuses each step's range reduction. The polynomial's
 // error on [-1,1] is below single-precision rounding; larger offsets
 // use the full elementary function without restricting the trajectory.
 if(max(abs(x.x),abs(x.y))<=1.){
  s=x*(1.+t*(-1./6.+t*(1./120.+t*(-1./5040.+t*(1./362880.-t/39916800.)))));
  c=1.+t*(-.5+t*(1./24.+t*(-1./720.+t*(1./40320.-t/3628800.))));
 }else{s=sin(x);c=cos(x);}
 return vec4(base.xz*c+base.yw*s,base.yw*c-base.xz*s).xzyw;
}
vec4 pgStaticFlow(vec2 delta,vec3 p,vec4 base,out float azimuth){
 vec4 tr=pgOffsetTrig(delta,base);float h=uParams.z,S=tr.x,b=uParams.y/h-tr.y,cb=tr.w,r=uParams.x+h*b*cb;
 float db=p.y/(b*b),df=p.z/(r*r);azimuth=h*df;
 return vec4(p.x,db,b*S*db*db+h*r*S*cb*df*df,-h*r*b*tr.z*df*df);
}
void pgStaticRK(vec3 q,vec3 p,float h,out vec3 Q,out vec3 P,out vec3 mean,out vec4 trig,out vec3 C,out vec2 Cp){
 trig=vec4(sin(q.x),cos(q.x),sin(q.y),cos(q.y));
 float f1,f2,f3,f4,f5,f6;
 vec4 k1=pgStaticFlow(vec2(0.),p,trig,f1),z=h*(1./5.*k1);
 vec4 k2=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f2);z=h*(3./40.*k1+9./40.*k2);
 vec4 k3=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f3);z=h*(44./45.*k1-56./15.*k2+32./9.*k3);
 vec4 k4=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f4);z=h*(19372./6561.*k1-25360./2187.*k2+64448./6561.*k3-212./729.*k4);
 vec4 k5=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f5);z=h*(9017./3168.*k1-355./33.*k2+46732./5247.*k3+49./176.*k4-5103./18656.*k5);
 vec4 k6=pgStaticFlow(z.xy,vec3(p.xy+z.zw,p.z),trig,f6),m=35./384.*k1+500./1113.*k3+125./192.*k4-2187./6784.*k5+11./84.*k6;
 mean=vec3(m.xy,35./384.*f1+500./1113.*f3+125./192.*f4-2187./6784.*f5+11./84.*f6);Q=q+h*mean;P=vec3(p.xy+h*m.zw,p.z);C=vec3(0.);Cp=vec2(0.);
 if(abs(Q.x)>HALFPI||abs(Q.y)>HALFPI){
  vec4 dense=-12715105075./11282082432.*k1+87487479700./32700410799.*k3-10690763975./1880347072.*k4+701980252875./199316789632.*k5-1453857185./822651844.*k6;
  float cf=-12715105075./11282082432.*f1+87487479700./32700410799.*f3-10690763975./1880347072.*f4+701980252875./199316789632.*f5-1453857185./822651844.*f6,f7;
  vec4 k7=pgStaticFlow(Q.xy-q.xy,P,trig,f7);dense+=69997945./29380423.*k7;
  C=vec3(dense.xy,cf+69997945./29380423.*f7);Cp=dense.zw;
 }
}
float pgDenseEvent(float start,float v0,float A,float B,float C,float bound,float h){
 float orient=sign(bound),d=(bound-start)*orient/h,v=v0*orient,a=(A+B+C)*orient;
 float root=sqrt(v*v+4.*a*d),f=v<0.?(root-v)/(2.*a):2.*d/(root+v);
 float residual=f*f*((f-1.)*B+(f*f-1.)*C),derivative=v0+f*(2.*A+f*(3.*B+4.*f*C));
 return f-residual*derivative/(derivative*derivative-residual*(A+f*(3.*B+6.*f*C)));
}
void pgStaticStep(vec3 q,vec3 p,inout float h,out vec3 Q,out vec3 P){
 vec3 mean,C;vec2 Cp;vec4 trig;pgStaticRK(q,p,h,Q,P,mean,trig,C,Cp);
 if(abs(Q.x)>HALFPI||abs(Q.y)>HALFPI){
  vec3 sc=pgStaticUnitScale(q),end=pgStaticUnitScale(Q),v0=p/(sc*sc),v1=P/(end*end);v0.z*=uParams.z;v1.z*=uParams.z;
  vec3 A=3.*mean-2.*v0-v1+C,B=v0+v1-2.*mean-2.*C;
  float event=2.;int axis=-1;float bound=0.;
  if(abs(Q.x)>HALFPI){bound=sign(Q.x)*HALFPI;event=pgDenseEvent(q.x,v0.x,A.x,B.x,C.x,bound,h);axis=0;}
  if(abs(Q.y)>HALFPI){float edge=sign(Q.y)*HALFPI,f=pgDenseEvent(q.y,v0.y,A.y,B.y,C.y,edge,h);if(f<event){event=f;bound=edge;axis=1;}}
  float unused;vec2 dp0=pgStaticFlow(vec2(0.),p,trig,unused).zw,dp1=pgStaticFlow(Q.xy-q.xy,P,trig,unused).zw,mp=(P.xy-p.xy)/h;
  vec2 Ap=3.*mp-2.*dp0-dp1+Cp,Bp=dp0+dp1-2.*mp-2.*Cp;
  Q=q+h*event*(v0+event*(A+event*(B+event*C)));Q[axis]=bound;
  P.xy=p.xy+h*event*(dp0+event*(Ap+event*(Bp+event*Cp)));h*=event;
 }
}
void pgStaticTransit(vec3 q,vec3 v,float temporal,int available,out vec3 Q,out vec3 V,out float distance,out int count){
 q.x/=uParams.z;vec3 P=v*pgStaticUnitScale(q);Q=q;distance=0.;count=0;
 float quality=pow(uStep/.1,.2),base=.28*quality/(uParams.z*sqrt(temporal*temporal+dot(v,v)));
 for(int j=0;j<available;j++){
  vec3 sc=pgStaticUnitScale(Q),k=P/(sc*sc);k.z*=uParams.z;float h=min(base,.35*quality/max(abs(k.x),1.e-7));
  h=min(h,.28*quality/max(max(abs(k.y),abs(k.z)),1.e-6));
  if(uCurveQuery!=0){float q=sqrt(uStep/.1);h=min(h,min(.055*q/(uParams.z*sqrt(temporal*temporal+dot(v,v))),.065*q/max(abs(k.x),1.e-7)));h=min(h,.06*q/max(max(abs(k.y),abs(k.z)),1.e-6));}
  vec3 next,momentum;pgStaticStep(Q,P,h,next,momentum);Q=next;P=momentum;distance+=h*uParams.z;count++;
  if(uCurveQuery!=0||abs(Q.x)>=HALFPI||abs(Q.y)>=HALFPI)break;
 }
 V=P/pgStaticUnitScale(Q);Q.x*=uParams.z;
}
void rimToFace(inout int chart,inout vec3 q,inout vec3 v,float sig){
  float cp=cos(q.z),sp=sin(q.z);
  v=vec3(-sig*v.y*cp-v.z*sp,-sig*v.y*sp+v.z*cp,v.x);
  q=vec3(uParams.x*cp,uParams.x*sp,q.x);chart=sig>0.?1:2;
}
void faceToRim(inout int chart,inout vec3 q,inout vec3 v){
  float sig=chart==1?1.:-1.,phi=atan(q.y,q.x),cp=cos(phi),sp=sin(phi);
  v=vec3(v.z,-sig*(cp*v.x+sp*v.y),-sp*v.x+cp*v.y);
  q=vec3(q.z,sig*HALFPI,phi);chart=3;
}uniform highp sampler2D nodes,tri,art;uniform int selectedMouth;uniform float cutHeight,sweepPart,deskScale;uniform vec3 deskLight;
 vec4 node(int n){return texelFetch(nodes,ivec2(n%1024,n/1024),0);}
 vec4 face(int n){return texelFetch(tri,ivec2(n%1024,n/1024),0);}
 bool box(vec3 ro,vec3 invD,vec3 a,vec3 b,float limit){
 vec3 t0=(a-ro)*invD,t1=(b-ro)*invD,l=min(t0,t1),h=max(t0,t1);
 return max(0.,max(l.x,max(l.y,l.z)))<=min(limit,min(h.x,min(h.y,h.z)));}

int sceneHit(vec3 ro,vec3 rd,inout float best,out vec2 bary){vec3 invD=1./rd;
 int stack[40];stack[0]=0;int top=1,id=-1;bary=vec2(0.);
 while(top>0){int ix=stack[--top];vec4 a=node(2*ix),b=node(2*ix+1);if(!box(ro,invD,a.xyz,b.xyz,best))continue;
 int child=int(a.w);if(child>=0){stack[top++]=child;stack[top++]=int(b.w);continue;}
 int start=-child-1;for(int j=0;j<int(b.w);j++){int f=5*(start+j);vec3 e1=face(f+1).xyz,e2=face(f+2).xyz,h=cross(rd,e2);
 float det=dot(e1,h);if(abs(det)<1.e-8)continue;vec3 rel=ro-face(f).xyz;float u=dot(rel,h)/det;if(u<0.||u>1.)continue;
 vec3 q=cross(rel,e1);float v=dot(rd,q)/det;if(v<0.||u+v>1.)continue;float tt=dot(e2,q)/det;if(tt>.0001&&tt<best){id=f;best=tt;bary=vec2(u,v);}}
 }
return id;}

uniform vec3 barA,barB,aim,shelfLight;uniform float roomScale;uniform sampler2D contacts,fibres;
float noisePaper(vec2 p){return texture(fibres,p).r-.5;}
void areaLight(vec3 world,vec3 n,vec3 v,float gloss,out float irradiance,out float highlight){
  irradiance=0.;highlight=0.;
  vec3 vis=vec3(1.);
 for(int j=0;j<3;j++){vec3 delta=mix(barA,barB,.11270167+float(j)*.38729833)-world;vec2 bary;float range=length(delta)-.025*roomScale;
 int id=sceneHit(world+n*.012*roomScale,normalize(delta),range,bary);if(id>=0&&int(face(id+3).w+.5)!=5)vis[j]=0.;}
  for(int i=0;i<12;i++){
    float t=(float(i)+.5)/12.;
    vec3 delta=(mix(barA,barB,t)-world)/roomScale;
    float d2=dot(delta,delta);
    vec3 l=delta*inversesqrt(max(d2,.000001));
    float cosine=max(dot(n,l),0.);
    float alignment=dot(-l,aim);
    float beam=max(alignment,0.)*smoothstep(-.22,.55,l.z*.76+alignment*.24);
    float visibility=mix(vis.x,vis.y,smoothstep(.1127,.50,t))+(vis.z-vis.y)*smoothstep(.5,.8873,t);
    float incoming=beam*14.8/(2.+d2)*visibility;
    irradiance+=incoming*cosine;
    highlight+=incoming*smoothstep(0.,.055,cosine)*pow(max(dot(n,normalize(l+v)),0.),gloss);
  }
}
vec3 deskColor(vec3 ro,vec3 rd){
 float best=1.e5;vec2 bary;int id=sceneHit(ro,rd,best,bary);
 if(id<0)return vec3(.09,.098,.096);
 vec3 world=ro+rd*best;vec4 surface=face(id+3),co=face(id+4);
 vec2 uv=vec2(face(id).w,face(id+1).w)+co.xy*bary.x+co.zw*bary.y;
 vec3 N=normalize(cross(face(id+1).xyz,face(id+2).xyz));if(dot(rd,N)>0.)N=-N;
    int material=int(surface.w+.5);
    if(material==5){return vec3(1.,.945,.814);}
    vec3 n=N,v=-rd;
    vec3 p=world/roomScale;
    vec3 albedo=surface.rgb;
    float gloss=18.,spec=.035;
    if(material==1){
      float grit=noisePaper(p.xy*.058)*.24+noisePaper(p.xy*.21)*.15;
      albedo*=1.+grit*.52;gloss=11.;spec=.024;
      vec2 mat=(uv-.5)*vec2(18.4,9.8);
      vec2 inset=abs(mat)-vec2(8.78,4.48);
      float edge=length(max(inset,0.))+min(max(inset.x,inset.y),0.)-.24;
      albedo=mix(albedo,vec3(.45,.63,.48),.52*(1.-smoothstep(.008,.023,abs(edge))));
    }else if(material==2){
      albedo*=1.+.22*noisePaper((p.xy+p.z*.43)*1.8);
    }else if(material==3){
      float freq=490.;
      albedo*=.96+.064*sin(freq*p.z)*(1.-smoothstep(.65,3.,freq*fwidth(p.z)))+.025*sin(65.*p.z);
    }else if(material==4){gloss=68.;spec=.34;}
    else if(material==6){
      if(dot(n,v)<0.)n=-n;
      float midrib=1.-smoothstep(.013,.045+fwidth(uv.y),abs(uv.y));
      float veins=abs(fract(uv.x*9.-abs(uv.y)*1.8)-.5);
      albedo*=.90+.18*uv.x+.08*(1.-smoothstep(.018,.085+fwidth(uv.x)*9.,veins));
      albedo+=vec3(.085,.089,.028)*midrib;
      gloss=27.;spec=.13;
    }else if(material==7 || material==8){gloss=material==8?196.:76.;spec=material==8?.25:.14;}
    else if(material==9)albedo=texture(art,uv).rgb*(1.+.10*noisePaper(p.xy*1.42));
    else if(material==11)albedo*=1.+.028*sin(p.x*47.+2.6*sin(p.y*.33))+.12*noisePaper(p.xy*vec2(.72,.08));
    float key,shine;areaLight(world,n,v,gloss,key,shine);
    vec3 mid=.5*(barA+barB);
    float bounced=exp(-dot(p.xy-mid.xy/roomScale,p.xy-mid.xy/roomScale)*.015);
    float ambient=.26+.23*max(n.z,0.)+.18*bounced;
    float contact=material==1 && n.z>.94?texture(contacts,(vec2((uv.x-.5)*18.4,(uv.y-.5)*9.8-1.05)/vec2(35.,16.2))+.5).r:1.;
    vec3 linear=pow(albedo,vec3(2.2))*(vec3(.81,.88,1.)*ambient*contact+vec3(.14,.20,.25)*max(dot(n,normalize(vec3(.5,-.45,.75))),0.)+vec3(1.,.80,.58)*1.23*key*mix(.70,1.,contact));
    vec3 toShelf=(shelfLight-world)/roomScale;
    float shelfDist=dot(toShelf,toShelf);
    vec3 shelfDir=toShelf*inversesqrt(max(.0001,shelfDist));
    float accent=19.*max(dot(n,shelfDir),0.)*smoothstep(.1,.85,shelfDir.z)/(1.+shelfDist);
    linear+=pow(albedo,vec3(2.2))*vec3(1.,.54,.24)*accent;
    linear+=vec3(1.,.76,.50)*shine*spec;
    if(material==4 || material==7 || material==8){
      vec3 reflection=reflect(-v,n);
      float strip=pow(max(dot(reflection,normalize(vec3(-.69,-.23,.70))),0.),12.);
      float fresnel=pow(1.-abs(dot(n,v)),3.);
      linear+=vec3(.86,.77,.62)*((material==4?.22:.055)*strip+(.01+.07*fresnel)*bounced);
      if(material==4){
        vec3 r=reflection;
        float ceiling=smoothstep(.05,.68,r.z);
        float warmBand=exp(-8.*abs(r.z+.23))*(.55+.45*r.y);
        linear+=vec3(.18,.17,.165)*ceiling+vec3(.30,.20,.115)*warmBand*bounced;
      }
    }
    vec3 deskColor=pow(vec3(1.)-exp(-linear*1.08),vec3(1./2.2));
    return deskColor;
  }
void main(){
 vec2 pixel=(2.*gl_FragCoord.xy-uResolution)/uResolution.x;
 vec3 v=normalize(uCamForward.yzw+uTanHalfFov*(pixel.x*uCamRight.yzw+pixel.y*uCamUp.yzw)),q=uCamQ;
 float time=0.,kt=-1.,scale=1.,L=HALFPI*uParams.z;int chart=0;rayPair=0;
 for(int iter=0;iter<uBudget;iter++){
  if(chart==0){
   float best=FAR;int m=0;
   for(int j=0;j<2;j++){float hit=mouthHit(q,v,time,kt,j,best);if(hit<best){m=j;best=hit;}}
   if(best>FAR*.5){if(iter==0)discard;outColor=vec4(deskColor(q,v),1.);return;}
   q+=v*best;time+=kt*best;
   if(iter==0){
    if(m!=selectedMouth)discard;vec3 lp=transpose(basis(m))*(q-center(m));
    if(mod(atan(lp.y,lp.x)+2.*PI,PI)>PI*sweepPart||q.z>cutHeight)discard;
   }
   externalToThroat4(chart,q,v,time,kt,scale,m);
  }else if(chart==3){
   vec3 sc=pgStaticScale(q),kc=v/sc;
   if(abs(q.x)>=L-2.e-5*uParams.z&&q.x*kc.x>0.){q.x=sign(q.x)*L;throatToExternal4(chart,q,v,time,kt,scale,q.x>0.?1:0);continue;}
   if(abs(q.y)>=HALFPI-2.e-6&&q.y*kc.y>0.){rimToFace(chart,q,v,sign(q.y));continue;}
   vec3 Q,V;float dt;int steps;pgStaticTransit(q,v,kt,uBudget-iter,Q,V,dt,steps);
   q=Q;v=normalize(V);time+=kt*dt;iter+=steps-1;
  }else{
   float faceExit=abs(v.z)>1.e-12?max(((v.z>0.?L:-L)-q.z)/v.z,0.):FAR;
   float aa=dot(v.xy,v.xy),bb=dot(q.xy,v.xy),cc=min(dot(q.xy,q.xy)-uParams.x*uParams.x,0.);
   float tr=aa>1.e-20?max((-bb+sqrt(max(bb*bb-aa*cc,0.)))/aa,0.):FAR;
   float dt=min(faceExit,tr);q+=v*dt;time+=kt*dt;
   if(faceExit<=tr)throatToExternal4(chart,q,v,time,kt,scale,v.z>0.?1:0);
   else faceToRim(chart,q,v);
  }
 }
 outColor=vec4(1.,0.,1.,1.);
}
