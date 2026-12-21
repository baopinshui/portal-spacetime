 type="x-shader/x-fragment">#version 300 es
precision highp float;
uniform float uInvC,uEpochSeconds;
precision highp int;
out vec4 outColor;
uniform vec2 uResolution;
uniform vec2 uViewOrigin;
uniform vec4 uScaleMap[16]; // lambda, reciprocal, offsets to/from the common epoch
uniform float uRulerExponent;
uniform float uInverseRuler;
uniform float uControlSpan[16];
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
bool finite1(float x){return !(isnan(x)||isinf(x));}
bool finite3(vec3 x){return !(any(isnan(x))||any(isinf(x)));}
float safeLength(vec3 v){return sqrt(max(dot(v,v),1.e-30));}
vec3 unit(vec3 v){return v/safeLength(v);}
float epsGeo(){return 2.e-6*min(uParams.x,min(uParams.y,uParams.z));}
vec3 center(int m){return uCenters[m];}
mat3 basis(int m){return uBases[m];}
float kappa(int m){return m%2==0?-1.:1.;}
// Exact inertial charts. Time is the FIRST component of every four-vector.
uniform vec3 uVelocities[16];
uniform float uClocks[16],uCamTime;
uniform float uRayMix,uRadiometry;
uniform vec2 uTraceRange;
float energyExponent=0.;
bool stopTrace(float E){
 if(uTraceRange.x==0.||uRayMix!=0.)return false;
 E*=exp2(energyExponent);
 return E>=uTraceRange.x||E<=uTraceRange.y;
}
void normalizeEnergy(inout float a){
 if(a>65536.||a<1./65536.){
  uint bits=floatBitsToUint(a),e=bits>>23;
  if(e>0u&&e<255u){
   a=uintBitsToFloat((bits&0x7fffffu)|0x3f800000u);
   energyExponent+=float(int(e)-127);
  }
 }
}
// Backward photons have unit frequency at the observer.
// D = nu_observer / nu_emitter. A backward ray carries E=1/D.
// Store reciprocal thresholds on the host so both sides agree at the boundary.
uniform vec4 uFrequency; // display, 1/display, cutoff (0 disables it), 1/cutoff
uniform vec2 uFrequencyLog; // 1/log2(display), 1/log2(cutoff/display)

float frequencyFade(float E){
 if(uRayMix==0.&&uTraceRange.x>0.&&(E>=uTraceRange.x||E<=uTraceRange.y))return 1.;
 if(uFrequency.z<=0.||uRayMix!=0.||(E<=uFrequency.x&&E>=uFrequency.y))return 0.;
 if(E>=uFrequency.z||E<=uFrequency.w)return 1.;
 return clamp(log2((E>1.?E:1./E)*uFrequency.y)*uFrequencyLog.y,0.,1.);
}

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
  inout float rayTime,inout float rayDT,inout float rayScale,int m,bool outerRim){
  rayPair=m/2;
  vec4 local=mouthLocalEvent(m,vec4(rayTime,q)),tangent=mouthLocalFour(m,vec4(rayDT,v));vec4 X=glueFour(m,local,true),K=glueFour(m,tangent,true);
  vec4 sca=uScaleMap[m];
  X.x=X.x*sca.y+sca.z;rayScale*=sca.x;
  vec3 x=X.yzw*sca.y;float speed=length(K.yzw),rho=length(x.xy),kap=kappa(m),L=HALFPI*uParams.z;
  rayTime=X.x;rayDT=uRayMix==0.?-1.:K.x/speed;rayScale*=speed;v=K.yzw/speed;
  if(!outerRim&&rho<=uParams.x*(1.+2.e-6)){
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
  vec4 sca=uScaleMap[m];x*=sca.x;rayScale*=sca.y;
  vec4 X=mouthWorldFour(m,glueFour(m,vec4(rayTime*sca.x+sca.w-mouthClock(m),x),false));
        X.yzw+=center(m);vec4 K=mouthWorldFour(m,glueFour(m,vec4(rayDT,w),false));
        float speed=length(K.yzw);q=X.yzw;rayTime=X.x;rayDT=uRayMix==0.?-1.:K.x/speed;v=K.yzw/speed;rayScale*=speed;chart=0;
}


// Convex cut-out: distance from a closed planar disk, minus B=a.
// Only the OUTER half-torus belongs to the cut-out. A full torus SDF would be wrong.
vec3 mouthDim;
float mouthEps(){return 2.e-6*min(mouthDim.x,min(mouthDim.y,mouthDim.z));}
float diskF(vec3 x){
  float dr=max(length(x.xy)-mouthDim.x,0.);
  return length(vec2(dr,x.z))-(mouthDim.y);
}
vec3 diskN(vec3 x){
  float rho=length(x.xy),dr=max(rho-mouthDim.x,0.);
  return unit(vec3(x.xy*(dr/max(rho,1.e-20)),x.z));
}
bool boxInterval(vec3 p,vec3 v,vec3 bounds,out float lo,out float hi){
  lo=0.;hi=FAR;
  for(int j=0;j<3;j++){
    if(abs(v[j])<1.e-10){if(abs(p[j])>bounds[j])return false;}
    else{float a=(-bounds[j]-p[j])/v[j],b=(bounds[j]-p[j])/v[j];
      lo=max(lo,min(a,b));hi=min(hi,max(a,b));}
  }
  return hi>=lo && hi>mouthEps();
}
// Fixed-cost algebraic intersection with an inertially moving rounded disk.
// Both the event and tangent are transformed; the returned parameter is the
// original caller's affine parameter, including when rayDT is zero.
float mouthUnresolvedDistance=FAR; // reset before testing both mouths in each external segment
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
// Double-single arithmetic is used only for quartic coefficients and its
// factorization. It resolves thin-rim root pairs without search iterations.










// Test the exterior torus in ray coordinates relative to the clipped slab.
// The large camera-to-slab distance must not round away the Newton correction.
float rimEntryOffset(vec4 roots,vec2 seeds,float scale,float closestOffset,float seedOffset,
                     vec3 pLo,vec3 d,float interval,float ep,float residualScale){
  float R=mouthDim.x,B=mouthDim.y,span=max(interval,ep);
  for(int j=0;j<6;j++){
    float offset=j<4?closestOffset+scale*roots[min(j,3)]:seedOffset+seeds[clamp(j-4,0,1)];
    if(!finite1(offset)||abs(offset)>.5*FAR)continue;
    if(offset<-.02*span-ep||offset>interval+.02*span+ep)continue;
    for(int polish=0;polish<2;polish++){
      vec3 q=pLo+offset*d;float rh=length(q.xy),dr=rh-R;
      float f=dr*dr+q.z*q.z-B*B;
      float df=2.*(dr*dot(q.xy,d.xy)/max(rh,1.e-30)+q.z*d.z);
      if(abs(df)>1.e-12*scale){float correction=f/df;if(abs(correction)<=.25*span)offset-=correction;}
    }
    if(offset< -ep||offset>interval+ep)continue;
    vec3 q=pLo+offset*d;float rh=length(q.xy),dr=rh-R;
    float f=dr*dr+q.z*q.z-B*B;
    float tolerance=max(residualScale*ep*max(B,abs(dr)),2.e-6*B*B);
    if(rh<R-ep||abs(f)>tolerance)continue;
    float entering=dr*dot(q.xy,d.xy)/max(rh,1.e-30)+q.z*d.z;
    // A convex rounded disk has at most one strictly entering intersection.
    if(entering< -1.e-9*B)return offset;
  }
  return FAR;
}

// Analytic affine intersection with the convex rounded disk.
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
  vec3 d=v/speed;float B=mouthDim.y,R=mouthDim.x,S=R+B,lo,hi;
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
  float ep=max(mouthEps(),2.e-7*S),f0=diskF(p);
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
  float shift=-dot(pLo,d);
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
  float span=max(hi-lo,ep);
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
  float offset=rimEntryOffset(roots,seed,S,shift,seedOrigin,pLo,d,hi-lo,ep,2.);
  if(offset<.5*FAR)return max(lo+offset,0.)/speed;
  if(grazingCandidate&&minimumF<0.&&minimumDr>0.){float r=length(minimumPoint.xy),rp=dot(minimumPoint.xy,d.xy)/r,b=minimumDr*rp+minimumPoint.z*d.z,c=rp*rp+minimumDr*(radialSpeed2-rp*rp)/r+d.z*d.z;
    float entry=minimumOffset-(b+sqrt(b*b-c*minimumF))/c;if(entry>=0.&&entry<span)return (lo+entry)/speed;mouthUnresolvedDistance=min(mouthUnresolvedDistance,(lo+minimumOffset)/speed);}
  return FAR;
}



// The inertial rim has H=(ps^2+pb^2/b^2+pp^2/r^2)/2.
// Time momentum and pp are cyclic. Integrate (sigma,beta,ps,pb/h) in xi=lambda/h.
uniform int uCurveQuery;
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
// Invert the endpoint-matching quadratic, then its quartic defect by one
// rational evaluation. Fixed work; no search, rejected step or RK replay.
// At an entering seam d=0 and v<0, select the second (returning) root.
float pgDenseEvent(float start,float v0,float A,float B,float C,float bound,float h){
 float orient=sign(bound),d=(bound-start)*orient/h,v=v0*orient,a=(A+B+C)*orient;
 float root=sqrt(v*v+4.*a*d),f=v<0.?(root-v)/(2.*a):2.*d/(root+v);
 float residual=f*f*((f-1.)*B+(f*f-1.)*C),derivative=v0+f*(2.*A+f*(3.*B+4.*f*C));
 return f-residual*derivative/(derivative*derivative-residual*(A+f*(3.*B+6.*f*C)));
}
// A step may leave a chart and return before its endpoint. Its quartic dense
// curve then has TWO crossings, although the endpoint is inside. Factor that
// polynomial analytically; reciprocal roots avoid dividing by a small quartic
// coefficient when the motion is almost quadratic. No boundary subdivision.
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
// A rim contains no ordinary surfaces. Carry canonical momenta continuously
// until the next chart event; the outer loop handles intersection/shading.
// A volumetric surface query consumes individual segments instead.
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

uniform float uSingEps;
float signedB(float s){float th=s/uParams.z;return abs(th)<.5?uParams.y-uParams.z+2.*uParams.z*pow(sin(.5*th),2.):uParams.y-uParams.z*cos(th);}
vec3 rimScale(vec3 q){
  float th=clamp(q.x/uParams.z,-HALFPI,HALFPI),be=clamp(q.y,-HALFPI,HALFPI);
  float b=signedB(th*uParams.z),A=uParams.x+b*max(cos(be),0.);
  return vec3(1.,abs(b),abs(A));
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
}

// Analytic stationary scenery, all in the SAME exterior Euclidean chart.


// RGB master curve fitted in display space, with fixed black and white points.
vec3 displayCurve(vec3 x){
  vec3 rgb = x + x*(1.-x)*(.425 + x*(.441 - .510*x));
  float luma = dot(rgb, vec3(.2126, .7152, .0722));
  return clamp(mix(vec3(luma), rgb, 1.10), 0., 1.);
}

vec3 shadeLit(vec3 base,vec3 n,vec3 rd,float dist,float rough,vec3 sun){
  vec3 halfV=unit(sun-rd);
  float light=.25+.75*max(dot(n,sun),0.);
  float spec=pow(max(dot(n,halfV),0.),mix(90.,8.,rough))*(1.-rough)*.9;
  vec3 col=base*light+vec3(spec);
  float fog=uFogDistance>0.?1.-exp(-dist/(uSceneScale*uFogDistance)):0.;
  return mix(col,vec3(.16,.23,.28),fog);
}

float hash13(vec3 p){p=fract(p*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
vec3 sky(vec3 d){
  vec3 c=mix(vec3(.16,.24,.33),vec3(.014,.026,.060),pow(clamp(d.y*.5+.5,0.,1.),.65));
  float sun=dot(d,unit(vec3(-.4,.85,.3)));
  c+=vec3(1.,.71,.36)*pow(max(sun,0.),600.)*.8;
  vec3 cell=floor(d*430.);float star=step(.9991,hash13(cell));
  c+=star*vec3(.75,.85,1.)*smoothstep(0.,.25,d.y);
  // Distant great-circle coordinate grid makes lensing and handedness easy to judge.
  float lon=atan(d.z,d.x),lat=asin(clamp(d.y,-1.,1.));
  vec2 grid=abs(fract(vec2(lon,lat)*12./PI+.5)-.5);
  float line=1.-smoothstep(.009,.017,min(grid.x,grid.y));
  c+=line*.035*vec3(.5,.8,1.);
  return c;
}

vec3 boxChecker(vec3 p,vec3 normal,vec3 halfSize,vec3 base,float footprint){
  vec2 uv=abs(normal.x)>.5?p.yz:(abs(normal.y)>.5?p.xz:p.xy);
  float characteristic=max(min(halfSize.x,halfSize.y),min(max(halfSize.x,halfSize.y),halfSize.z));
  float cell=max(.001,min(.5*uSceneScale,.5*characteristic));
  uv/=cell;float width=max(2.*footprint/cell,.0001);
  // Integrate the alternating square waves over the pixel footprint, avoiding
  // flickering at a distance. Coordinates remain attached to each moving body.
  vec2 lo=1.-abs(mod(uv-width*.5,2.)-1.),hi=1.-abs(mod(uv+width*.5,2.)-1.);
  vec2 wave=clamp((hi-lo)/width,-1.,1.);
  float checker=.5-.5*wave.x*wave.y;
  return base*mix(.28,1.,checker);
}

// Inertial rigid worldtubes, clipped at the ACTUAL material-point seam events.
// Rows are precomputed on scene edits; rays use affine slab / quadratic roots.
uniform highp sampler2D uObjects;
uniform int uObjectCount,uObjectHeads[17];
uniform vec3 uObjectLower[17],uObjectUpper[17];
// Bounds enclose every material event, including all periodic copies.
// Disjoint segment AABBs prove that the finite ray segment cannot hit a body.
bool emptyFaceSegment(int chart,vec3 start,vec3 end){
  int group=chart+2*rayPair;
  if(uObjectHeads[group]>=uObjectCount)return true;
  return any(lessThan(max(start,end),uObjectLower[group]))||any(greaterThan(min(start,end),uObjectUpper[group]));
}
vec4 obj(int row,int column){return texelFetch(uObjects,ivec2(column,row),0);}
float mdot4(vec4 a,vec4 b){return -a.x*b.x+dot(a.yzw,b.yzw);}
bool objectClip(int row,vec4 X,float proper){
  vec4 c=obj(row,10),lim=obj(row,11),n0=obj(row,8),n1=obj(row,9);
  vec3 halfSize=obj(row,5).xyz;float objectEps=2.4e-7*min(halfSize.x,min(halfSize.y,halfSize.z));
  float e0=4.8e-7*(dot(abs(n0),abs(X))+abs(c.x))+objectEps;
  float e1=4.8e-7*(dot(abs(n1),abs(X))+abs(c.y))+objectEps;
  if(c.z>.5&&dot(n0,X)+c.x < -e0)return false;
  if(c.w>.5&&dot(n1,X)+c.y < -e1)return false;
  float timeEps=4.8e-7*abs(proper)+objectEps;
  return proper>=lim.x-timeEps&&proper<=lim.y+timeEps;
}
bool bodySlab(vec3 p,vec3 d,vec3 halfSize,out vec2 times,out vec3 nearN,out vec3 farN){
  times=vec2(-FAR,FAR);nearN=vec3(0.);farN=vec3(0.);
  for(int a=0;a<3;a++){
    if(abs(d[a])<1.e-12){if(abs(p[a])>halfSize[a])return false;}
    else{
      float x=(-halfSize[a]-p[a])/d[a],y=(halfSize[a]-p[a])/d[a];
      vec3 no=vec3(0.);no[a]=-sign(d[a]);
      float l=min(x,y),h=max(x,y);
      if(l>times.x){times.x=l;nearN=no;}
      if(h<times.y){times.y=h;farN=-no;}
      if(times.x>times.y)return false;
    }
  }
  return times.y>epsGeo();
}
vec2 quadraticRoots(float a,float b,float c){
  if(abs(a)<1.e-18){if(abs(b)<1.e-18)return vec2(FAR);return vec2(-c/(2.*b),FAR);}
  float D=b*b-a*c;if(D<0.)return vec2(FAR);
  float q=-b-(b>=0.?1.:-1.)*sqrt(max(D,0.));
  if(abs(q)<1.e-25)return vec2(-b/a);
  float x=q/a,y=c/q;return vec2(min(x,y),max(x,y));
}
// Seven-segment glyphs: a,b,c,d,e,f,g. Fixed loops; no digit atlas or texture IO.
int digitMask(int d){
  if(d==0)return 63;if(d==1)return 6;if(d==2)return 91;if(d==3)return 79;if(d==4)return 102;
  if(d==5)return 109;if(d==6)return 125;if(d==7)return 7;if(d==8)return 127;return 111;
}
float segmentGlyph(vec2 uv,int mask,float aa){
  float ink=0.;
  for(int k=0;k<7;k++){
    if((mask&(1<<k))==0)continue;
    vec2 c=k==0?vec2(.5,.90):k==1?vec2(.82,.70):k==2?vec2(.82,.30):k==3?vec2(.5,.10):k==4?vec2(.18,.30):k==5?vec2(.18,.70):vec2(.5,.50);
    vec2 sz=(k==0||k==3||k==6)?vec2(.26,.045):vec2(.045,.16);
    float sd=max(abs(uv.x-c.x)-sz.x,abs(uv.y-c.y)-sz.y);
    ink=max(ink,1.-smoothstep(-aa,aa,sd));
  }
  return ink;
}
vec3 clockColor(vec3 p,vec3 normal,vec3 h,float reading,vec3 body,float footprint){
  vec2 uv;
  if(abs(normal.z)>.5)uv=vec2(normal.z*p.x,p.y)/h.xy;
  else if(abs(normal.x)>.5)uv=vec2(-normal.x*p.z,p.y)/h.zy;
  else uv=vec2(p.x,-normal.y*p.z)/h.xz;
  vec2 panel=vec2(.91,.42),edge=abs(uv)-panel;
  float border=max(edge.x,edge.y);
  vec3 c=body*(.55+.45*step(0.,border));
  if(border>0.)return c;
  c=vec3(.010,.014,.018);
  // Signed decimal, up to seven integral digits, one tenth. Every face shows τ_hit.
  float rounded=floor(abs(reading)*10.+.5)/10.;
  int digits=int(clamp(floor(log(max(rounded,1.))/log(10.))+1.,1.,7.));
  int cells=digits+3;
  float horizontal=(uv.x/panel.x*.5+.5)*float(cells);
  int cell=int(floor(horizontal));vec2 guv=vec2(fract(horizontal),(uv.y/.33*.5+.5));
  if(guv.y<0.||guv.y>1.||cell<0||cell>=cells)return c;
  float aa=clamp(footprint/max(min(h.x,min(h.y,h.z)),1.e-6)*float(cells),.012,.18),ink=0.;
  if(cell==0){
    ink=segmentGlyph(guv,64,aa);
    if(reading>=0.){float d=max(abs(guv.x-.5)-.045,abs(guv.y-.5)-.20);ink=max(ink,1.-smoothstep(-aa,aa,d));}
  }else if(cell==digits+1){float d=length((guv-vec2(.5,.14))*vec2(1.,.75))-.07;ink=1.-smoothstep(-aa,aa,d);}
  else{
    float power=cell<=digits?pow(10.,float(digits-cell)):0.1;
    int d=int(mod(floor(rounded/power+.0008),10.));
    ink=segmentGlyph(guv,digitMask(d),aa);
  }
  if(abs(reading)>9999999.)ink=segmentGlyph(guv,64,aa);
  return mix(c,vec3(1.,.95,.72)*1.6,ink);
}
// Past-directed photon, normalized to unit frequency in the observer's frame.
// Its contraction with the emitter's four-velocity includes source motion even
// for a stationary camera. Avoid gamma-|u| cancellation for a fast approach.
float emitterFrequency(vec4 K,vec4 U,float rayScale){
  float speed=length(U.yzw);
  if(speed>1.e-8){
    vec3 sum=unit(K.yzw)+U.yzw/speed;
    float restEnergy=1./(U.x+speed)+.5*speed*dot(sum,sum);
    return (rayScale*(uRayMix==0.?-K.x:length(K.yzw))*restEnergy);
  }
  return (rayScale*(uRayMix==0.?mdot4(K,U):length(K.yzw)*U.x+dot(K.yzw,U.yzw)));
}
// Adapted from NPGS/Shaders/黑洞 留档/BlackHole_common.glsl:
// WavelengthToRgb and SampleBackground's three monochromatic RGB components.
vec3 WavelengthToRgb(float wavelength){
  vec3 c=vec3(0.);
  if(wavelength<=380.)c=vec3(1.,0.,1.);
  else if(wavelength<440.)c=vec3((440.-wavelength)/60.,0.,1.);
  else if(wavelength<490.)c=vec3(0.,(wavelength-440.)/50.,1.);
  else if(wavelength<510.)c=vec3(0.,1.,(510.-wavelength)/20.);
  else if(wavelength<580.)c=vec3((wavelength-510.)/70.,1.,0.);
  else if(wavelength<645.)c=vec3(1.,(645.-wavelength)/65.,0.);
  else c=vec3(1.,0.,0.);
  float factor=.3;
  if(wavelength>=380.&&wavelength<420.)factor=.3+.7*(wavelength-380.)/40.;
  else if(wavelength>=420.&&wavelength<645.)factor=1.;
  else if(wavelength>=645.&&wavelength<=750.)factor=.3+.7*(750.-wavelength)/105.;
  return c*factor/sqrt(c.r*c.r+2.25*c.g*c.g+.36*c.b*c.b)*(.1*(c.r+c.g+c.b)+.9);
}
vec3 shiftRGB(vec3 color,float D){
  D=clamp(D,uFrequency.y,uFrequency.x);
  vec3 shifted=color.r*WavelengthToRgb(max(453.,645./D))
    +color.g*1.5*WavelengthToRgb(max(416.,510./D))
    +color.b*.6*WavelengthToRgb(max(380.,440./D));
  float originalStrength=dot(color,vec3(.3,.6,.1));
  float shiftedStrength=dot(shifted,vec3(.3,.6,.1));
  vec3 spectral=shifted*(originalStrength/max(shiftedStrength,.001));
  float edge=smoothstep(.70,1.,abs(log2(D))*uFrequencyLog.x);
  vec3 hue=D<1.?vec3(1.,0.,0.):vec3(.55,0.,1.);
  return mix(spectral,hue*(originalStrength/dot(hue,vec3(.3,.6,.1))),edge);
}
// Traversal records the nearest valid material event. Shade only that event,
// after all worldtubes have been tested (especially expensive clock glyphs).
float objectReadingOffset=0.,nearestReading;
int nearestRow;bool nearestAttached=false;vec4 nearestAttachedU;float nearestAttachedGlyph=0.;
vec3 nearestPosition,nearestNormal,nearestDirection;
void acceptObjectHit(int row,float hit,vec3 localN,vec3 p,vec3 d,vec4 X,vec4 K,
  float tau0,float tauD,inout float best){
  if(!(hit>epsGeo())||hit>=best||!finite1(hit))return;
  float reading=tau0+hit*tauD;vec4 event=X+hit*K;
  if(!objectClip(row,event,reading-obj(row,5).w))return;
  nearestAttached=false;nearestRow=row;nearestReading=(reading+objectReadingOffset)*uInvC*obj(row,11).z+obj(row,12).w;
  nearestPosition=p+hit*d;nearestNormal=localN;nearestDirection=d;best=hit;
}
// One bounded worldtube per label: a thin pair-colored plate and raised glyphs
// on both faces. Slab intersections keep the letters genuinely three-dimensional.
void labelBox(vec3 p,vec3 d,vec3 center,vec3 halfSize,vec2 axis,inout float best,inout vec3 normal){
  vec2 across=vec2(-axis.y,axis.x);vec3 q=p-center;
  vec3 localP=vec3(dot(q.xy,axis),dot(q.xy,across),q.z);
  vec3 localD=vec3(dot(d.xy,axis),dot(d.xy,across),d.z);
  // Vector slabs avoid duplicating the general per-axis clipping loop for
  // every glyph stroke inside the large portal tracer on D3D compilers.
  bvec3 parallel=lessThan(abs(localD),vec3(1.e-12));
  if(any(bvec3(parallel.x&&abs(localP.x)>halfSize.x,parallel.y&&abs(localP.y)>halfSize.y,parallel.z&&abs(localP.z)>halfSize.z)))return;
  vec3 inv=mix(vec3(-1.),vec3(1.),greaterThanEqual(localD,vec3(0.)))/max(abs(localD),vec3(1.e-12));
  vec3 a=(-halfSize-localP)*inv,b=(halfSize-localP)*inv;
  vec3 lo=mix(min(a,b),vec3(-FAR),parallel),hi=mix(max(a,b),vec3(FAR),parallel);
  float nearT=max(lo.x,max(lo.y,lo.z)),farT=min(hi.x,min(hi.y,hi.z));
  if(nearT>farT||farT<=epsGeo()||nearT>=best)return;
  bool entering=nearT>epsGeo();float t=entering?nearT:farT;
  if(t>=best)return;
  vec3 face=entering?lo:hi,n=vec3(0.);int dim=face.x==t?0:face.y==t?1:2;
  n[dim]=(entering?-1.:1.)*sign(localD[dim]);
  best=t;normal=vec3(n.x*axis+n.y*across,n.z);
}
void portalLabelHit(int row,vec3 p,vec3 d,vec3 h,bool letterB,
  vec4 X,vec4 K,float tau0,float tauD,inout float best){
  // Reject the thin complete plaque before traversing its raised strokes.
  bvec3 parallel=lessThan(abs(d),vec3(1.e-12));
  if(any(bvec3(parallel.x&&abs(p.x)>h.x,parallel.y&&abs(p.y)>h.y,parallel.z&&abs(p.z)>h.z)))return;
  vec3 inv=mix(vec3(-1.),vec3(1.),greaterThanEqual(d,vec3(0.)))/max(abs(d),vec3(1.e-12));
  vec3 a=(-h-p)*inv,b=(h-p)*inv;
  vec3 lo=mix(min(a,b),vec3(-FAR),parallel),hi=mix(max(a,b),vec3(FAR),parallel);
  float entry=max(lo.x,max(lo.y,lo.z)),exitT=min(hi.x,min(hi.y,hi.z));
  if(entry>exitT||exitT<=epsGeo()||entry>=best)return;
  float nearest=best;vec3 normal=vec3(0.);
  labelBox(p,d,vec3(0.),vec3(h.xy,h.z*.24),vec2(1.,0.),nearest,normal);
  float scale=h.x/.19;
  int count=letterB?10:3,start=letterB?3:0;
  for(int part=0;part<2*count;part++){
    float side=part<count?-1.:1.;
    // The opaque plate usually already occludes the entire opposite face.
    // This interval test also handles edge-on rays and origins inside a plaque.
    float z=side*h.z*.62,dz=h.z*.38;
    if(abs(d.z)<1.e-12){if(abs(p.z-z)>dz)continue;}
    else {float a=(z-dz-p.z)/d.z,b=(z+dz-p.z)/d.z;
      if(max(a,b)<=epsGeo()||min(a,b)>=nearest)continue;}
    int stroke=start+part%count;
    vec4 bar=obj(uObjectCount,stroke),axis=obj(uObjectCount+1,stroke);
    labelBox(p,d,vec3(bar.xy*vec2(side,1.)*scale,z),
      vec3(bar.zw*scale,dz),axis.xy*vec2(side,1.),nearest,normal);
  }
  acceptObjectHit(row,nearest,normal,p,d,X,K,tau0,tauD,best);
}
void shadeObjectHit(vec4 K,float rayScale,float pathLength,float hit,out vec3 color,out float sourceEnergy){
  int row=nearestRow;float reading=nearestReading;
  vec3 localN=nearestNormal,d=nearestDirection;
  vec4 meta=obj(row,7),info=obj(row,6);int shape=int(info.w+.5);
  vec3 pos=nearestPosition,base=info.xyz;
  vec3 viewDirection=unit(d);
  float distance=pathLength+hit;
  float fp=max(.001,distance*uTanHalfFov/uResolution.x);
  if(shape==0||shape==2)base=boxChecker(pos,localN,obj(row,5).xyz,base,fp/max(abs(dot(localN,viewDirection)),.12));
  if(shape==0)base=clockColor(pos,localN,obj(row,5).xyz,reading,base,fp);
  if(shape==1&&meta.y>.5&&meta.y<1.5)base*=mix(.22,1.,step(0.,sin(atan(localN.z,localN.x)*12.)*sin(acos(clamp(localN.y,-1.,1.))*10.)));
  if(shape==1&&meta.y>1.5){
    // Both mouths use the same local face sign. Front-to-front gluing makes
    // the cap seen after crossing and turning around retain its color.
    float edge=min(.08,max(.002,fp/max(obj(row,5).z,.001)));
    vec3 cap=localN.z>=0.?vec3(1.,.52,.035):vec3(.025,.46,1.);
    base=mix(info.xyz,cap,smoothstep(.34-edge,.34+edge,abs(localN.z)));
  }
  if(shape==5){float glyph=nearestAttached?nearestAttachedGlyph:(abs(pos.z)>obj(row,5).z*.2401?sign(pos.z):0.);if(glyph!=0.)base=glyph>0.?vec3(1.,.52,.035):vec3(.025,.46,1.);}
  if(shape==4){
    float cell=max(obj(row,5).x,.01),checker=mod(floor(pos.x/cell)+floor(pos.z/cell),2.);
    checker=mix(checker,.5,smoothstep(cell*.12,cell*.6,fp));
    vec3 quad=pos.x>=0.?(pos.z>=0.?vec3(.90,.15,.09):vec3(.46,.10,.86)):(pos.z>=0.?vec3(.60,.82,.04):vec3(.02,.57,.76));
    base=quad*mix(.20,.52,checker);
    vec2 grid=abs(fract(pos.xz/cell+.5)-.5)*cell;
    float line=1.-smoothstep(.012*cell,.012*cell+fp,min(grid.x,grid.y));base=mix(base,quad*.8,line*.65);
    float ax=1.-smoothstep(.025*cell,.025*cell+fp,min(abs(pos.x),abs(pos.z)));base=mix(base,vec3(.8),ax*.75);
  }
  // This is illustrative lighting, not a second light-ray simulation. Keep its
  // direction in material coordinates across every atlas copy of the body.
  // Both the normal and view direction are in that same comoving frame.
  color=shadeLit(base,localN,viewDirection,distance,shape==1?.24:.65,unit(obj(row,12).xyz));
  if(shape==0){vec3 emissive=max(base-vec3(1.),vec3(0.));color+=emissive;}

  sourceEnergy=emitterFrequency(K,nearestAttached?nearestAttachedU:obj(row,1),rayScale)/obj(row,11).z;
}
vec3 cycleCoordinates(vec3 p,vec4 rotation,float cycles){
  float angle=mod(-cycles*rotation.w,2.*PI),c=cos(angle),s=sin(angle);vec3 axis=rotation.xyz;
  return p*c+cross(axis,p)*s+axis*dot(axis,p)*(1.-c);
}
// glyph=0 is the pair-colored plate; +/-1 is the raised letter on that side.
// A distance-tolerance hit lies outside the exact surface, so its z alone
// cannot reliably distinguish the plate from the lettering.
float scene4(int chart,vec3 ro,vec3 rd,float rayTime,float rayDT){
  float best=FAR;
  vec4 X=vec4(rayTime,ro),K=vec4(rayDT,rd);
  nearestRow=-1;int nextRow=uObjectHeads[chart==0?0:chart+2*rayPair],copy=-1;
  while(nextRow<uObjectCount){
    int row=nextRow;
    vec4 meta=obj(row,7);int following=int(meta.w+.5);
    vec4 repeatData=obj(row,13);
    
    vec4 O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6);
    float cycle=0.;
    if(repeatData.x>0.){
      cycle=floor((rayTime+rayDT*max(0.,dot(obj(row,14).xyz-ro,rd))-O.x)/repeatData.x)+float(copy);
      copy++;if(copy>1){nextRow=following;copy=-1;}
    }else {nextRow=following;copy=-1;}
    vec4 X=vec4(rayTime-cycle*repeatData.x,ro);
    objectReadingOffset=cycle*repeatData.y;
    vec4 offset=X-O;
    float tau0=sz.w-mdot4(U,offset),tauD=-mdot4(U,K);int shape=int(info.w+.5);
    vec2 life=obj(row,11).xy;float elapsed=tau0-sz.w;
    if(abs(tauD)<1.e-12){if(elapsed<life.x||elapsed>life.y)continue;}
    else {float a=(life.x-elapsed)/tauD,b=(life.y-elapsed)/tauD;if(max(a,b)<0.||min(a,b)>best)continue;}
    // The worldtube fits inside a lab-frame sphere at each simultaneous time:
    // Lorentz contraction can only shrink this enclosing rest-frame sphere.
    // Reject rays before fetching the material tetrad or rotating loop copies.
    if(shape!=4){
      vec3 velocity=U.yzw/U.x,relative=offset.yzw-velocity*offset.x,direction=K.yzw-velocity*K.x;
      float a=dot(direction,direction),b=dot(relative,direction),radius2=dot(sz.xyz,sz.xyz);
      float closest=a>1.e-24?clamp(-b/a,0.,best):0.;vec3 miss=relative+closest*direction;
      if(dot(miss,miss)>radius2*(1.+2.e-5)+1.e-8)continue;
    }
    vec4 E0=obj(row,2),E1=obj(row,3),E2=obj(row,4);
    vec3 p=vec3(mdot4(E0,offset),mdot4(E1,offset),mdot4(E2,offset));
    vec3 d=vec3(mdot4(E0,K),mdot4(E1,K),mdot4(E2,K));
    vec4 rotation=obj(row,15);if(rotation.w!=0.){p=cycleCoordinates(p,rotation,cycle);d=cycleCoordinates(d,rotation,cycle);}
    if(shape==4){
      if(abs(d.y)>1.e-12)acceptObjectHit(row,-p.y/d.y,vec3(0.,-sign(d.y),0.),p,d,X,K,tau0,tauD,best);
      continue;
    }
    // One cheap worldtube bounding sphere rejects most rows before slab / glyph work.
    float bound=length(sz.xyz),aa=dot(d,d),bb=dot(p,d),cc=dot(p,p)-bound*bound;
    float disc=bb*bb-aa*cc;
    if(disc<0.||(-bb+sqrt(max(disc,0.)))<=0.)continue;
    if(shape==1){
      vec2 roots=quadraticRoots(aa,bb,dot(p,p)-sz.x*sz.x);
      for(int k=0;k<2;k++){float t=roots[k];acceptObjectHit(row,t,unit(p+t*d),p,d,X,K,tau0,tauD,best);}
    }else if(shape==5){
      portalLabelHit(row,p,d,sz.xyz,meta.y>.5,X,K,tau0,tauD,best);
    }else if(shape==3){
      float radius=sz.x/3.,neck=.42*sz.z,tip=sz.z,tail=-sz.z,coneH=tip-neck,coneSlope=sz.x/coneH;
      vec2 roots=quadraticRoots(dot(d.xy,d.xy),dot(p.xy,d.xy),dot(p.xy,p.xy)-radius*radius);
      for(int k=0;k<2;k++){float t=roots[k],z=p.z+t*d.z;if(z>=tail&&z<=neck)acceptObjectHit(row,t,vec3(unit(vec3(p.xy+t*d.xy,0.)).xy,0.),p,d,X,K,tau0,tauD,best);}
      float s2=coneSlope*coneSlope,z0=tip-p.z;
      roots=quadraticRoots(dot(d.xy,d.xy)-s2*d.z*d.z,dot(p.xy,d.xy)+s2*z0*d.z,dot(p.xy,p.xy)-s2*z0*z0);
      for(int k=0;k<2;k++){float t=roots[k];vec3 hit=p+t*d;if(hit.z>=neck&&hit.z<=tip)acceptObjectHit(row,t,unit(vec3(hit.xy,s2*(tip-hit.z))),p,d,X,K,tau0,tauD,best);}
      if(abs(d.z)>1.e-12){
        float t=(tail-p.z)/d.z;if(length(p.xy+t*d.xy)<=radius)acceptObjectHit(row,t,vec3(0.,0.,-1.),p,d,X,K,tau0,tauD,best);
        t=(neck-p.z)/d.z;float r=length(p.xy+t*d.xy);if(r>=radius&&r<=sz.x)acceptObjectHit(row,t,vec3(0.,0.,-1.),p,d,X,K,tau0,tauD,best);
      }
    }else{
      vec2 times;vec3 nearN,farN;
      if(!bodySlab(p,d,sz.xyz,times,nearN,farN)||times.x>=best)continue;
      acceptObjectHit(row,times.x,nearN,p,d,X,K,tau0,tauD,best);
      acceptObjectHit(row,times.y,farN,p,d,X,K,tau0,tauD,best);
    }
  }
  return best;
}


// A cut is one bank of the cylinder and its cap, expressed in the
// inertial development of each mouth. w=sign*z. H=max(h,T+b).
uniform vec4 uCut[16];  // sign, h, (b+epoch), low
uniform vec4 uCutTilt[16]; // transverse displacement per unit w, start w, rim bound
uniform float uCutClock[16]; // epoch * (paired dilation - 1)
uniform vec3 uEmptyCone;
uniform ivec2 uCutContact;
int lastBank=-1,lastPiece=0;
// In big-mouth coordinates F sends T+w to d + k exp(eta) (T+w).
// On the invariant half-line T+w>lower, each lap starts with w>=wMin.
// A positive axial boost increases dw/|dx_perp| when dw>dT>=0.
// Thus the ray clears the small markers and reaches the big cap or its
// outward wall at w>a. The same inequalities hold for every later lap.
bool emptyLaps(int m,int part,vec4 X,vec4 K){
 if(float(m+1)!=uEmptyCone.x)return false;
 vec4 P=mouthLocalEvent(m,X),D=mouthLocalFour(m,K);float signZ=uCut[m].x;
 float w=signZ*D.w;
 return (part!=1||dot(P.yz,D.yz)>0.)&&P.x+signZ*P.w>uEmptyCone.y
  &&D.x>=0.&&w>D.x&&w>length(D.yz)*uEmptyCone.z;
}
float cutHit(int m,vec4 X,vec4 K,float limit,out int piece,out vec2 gap){
 vec4 C=uCut[m];piece=0;
 gap=vec2(FAR);
 if(C.x==0.)return FAR;
 vec4 P=mouthLocalEvent(m,X),D=mouthLocalFour(m,K);vec3 H=uCutTilt[m].xyz;
 float R=uParams.x*uScaleMap[m].x;
 int last=lastBank==m?lastPiece:0;
 // A rim exit has rho>=R exactly. When its radial derivative is
 // nonnegative the complete outgoing chord misses the cut cylinder.
 // Re-solving the zero-distance root can create a spurious inverse lap.
 if(last==4&&H.z==0.&&dot(P.yz,D.yz)>=0.){
  gap=vec2(0.);return FAR;
 }
 // The starting point is exactly on H(T). Moving faster than both
 // branches puts the whole half-ray above the slab, including at its rim.
 if((last==2||last==5)&&C.x*D.w>max(0.,D.x)){gap=vec2(0.,FAR);return FAR;}
 float best=FAR;
 float A=dot(D.yz,D.yz),b=dot(P.yz,D.yz);
 if(A>0.){
  vec2 roots=vec2(FAR);
  if((last==1&&H.z==0.)||last==3)roots=vec2(-2.*b/A,0.);
  else{
   float f=P.y*D.z-P.z*D.y,d=R*R*A-f*f;
   if(d>0.){
    float q=-b-(b>=0.?1.:-1.)*sqrt(d);
    roots=vec2(q/A,(dot(P.yz,P.yz)-R*R)/q);
   }
  }
  gap=max(vec2(0.),vec2(min(roots.x,roots.y),max(roots.x,roots.y)));
  for(int n=0;n<2;n++){
   float s=roots[n];if(s<=0.||s>=limit)continue;
   float z=C.x*(P.w+s*D.w);
   if(z<C.w||z>max(C.y,C.z+P.x+s*D.x)||(H.z>0.&&z>H.z))continue;
   float B=uParams.y*uScaleMap[m].x;if(z>B){best=limit=s;piece=1;}
   else if(z>=-B&&b+s*A>0.){best=limit=s;piece=3;}
  }
 }else if(dot(P.yz,P.yz)<R*R)gap.x=0.;
 if(H.z>0.){
  vec2 r=P.yz-H.xy*(C.x*P.w-H.z),v=D.yz-H.xy*(C.x*D.w);
  float a=dot(v,v),b=dot(v,r),f=r.x*v.y-r.y*v.x,d=a*R*R-f*f;
  if(a>0.&&d>0.){
   float q=-b-(b>=0.?1.:-1.)*sqrt(d);
   vec2 roots=last==1?vec2(-2.*b/a,0.):vec2(q/a,(dot(r,r)-R*R)/q);
   for(int n=0;n<2;n++){
    float s=roots[n],z=C.x*(P.w+s*D.w);
    if(s>0.&&s<limit&&z>H.z&&z<=max(C.y,P.x+s*D.x+C.z)){best=limit=s;piece=1;}
   }
  }
 }
 for(int n=0;n<2;n++){
  if(last==2+3*n||(n==1&&C.z< -1.e28))continue;
  float slope=n==0?C.x*D.w:C.x*D.w-D.x;
  if(slope==0.)continue;
  float s=((n==0?C.y:P.x+C.z)-C.x*P.w)/slope;
  if(s<=0.||s>=limit)continue;
  if((P.x+D.x*s+C.z>C.y)!=(n==1))continue;
  vec2 r=P.yz+s*D.yz-H.xy*(C.x*(P.w+s*D.w)-H.z);
  if(dot(r,r)<R*R){best=limit=s;piece=2+3*n;}
 }
 return best;
}
// The old disk solver now visits only the exterior radial intervals. The
// central interval is empty in this development, even for an accelerating
// aperture. Both endpoints of the interval are exact cylinder roots.
float atlasHit(int m,vec4 X,vec4 K,float limit,out int piece){
 vec2 gap;float best=cutHit(m,X,K,limit,piece,gap);
 bool host=uCut[m].x!=0.;
 if(host&&lastBank==m&&(lastPiece==3||lastPiece==4))return best;
 limit=min(limit,best);
 vec2 bounds=vec2(0.,limit);
 if(host){
  vec4 P=mouthLocalEvent(m,X),D=mouthLocalFour(m,K);
  float dir=uCut[m].x,w=dir*P.w,v=dir*D.w;
  float pad=2.e-5*uParams.x*uScaleMap[m].x;
  vec2 slab=vec2(uCut[m].w-pad,uCutTilt[m].w+pad)-w;
  if(v==0.){if(slab.x>0.||slab.y<0.)return best;}
  else{
   slab/=v;
   bounds=vec2(max(0.,min(slab.x,slab.y)),min(limit,max(slab.x,slab.y)));
   if(bounds.y<=bounds.x)return best;
  }
  }
 for(int side=0;side<2;side++){
  float a=side==0?bounds.x:max(gap.y,bounds.x),b=side==0?min(gap.x,bounds.y):bounds.y;
  if(a>=bounds.y)break;
  if(!(b>a))continue;
  vec4 Y=X+K*a;float previous=mouthUnresolvedDistance;mouthUnresolvedDistance=FAR;
  mouthDim=uParams*uScaleMap[m].x;float hit=mouthHitLocal(mouthLocalEvent(m,Y).yzw,mouthLocalFour(m,K).yzw,b-a);
  mouthUnresolvedDistance=min(previous,a+mouthUnresolvedDistance);
  if(hit>=b-a)continue;
  if(host){
   vec2 r=mouthLocalEvent(m,Y+hit*K).yz;
   float R=uParams.x*uScaleMap[m].x;
   if(dot(r,r)<=R*R)continue;
  }
  piece=host?4:0;return a+hit;
 }
 return best;
}
void crossCut(int m,int piece,inout vec3 q,inout vec3 v,inout float t,inout float kt,inout float scale){
 int j=m^1;
 vec4 X=glueFour(m,mouthLocalEvent(m,vec4(t,q)),true);
 vec4 K=glueFour(m,mouthLocalFour(m,vec4(kt,v)),true);
 vec4 a=uScaleMap[m],b=uScaleMap[j];
 // Carry the solved constraint through the similarity, without subtracting
 // the moving centre a second time to recover a known fixed cap depth.
 if(piece==2)X.w=uCut[m].x*uCut[m].y;
 X.w=-X.w;K.w=-K.w;
 X*=b.x*a.y;X.x+=uCutClock[m];
 X.x-=mouthClock(j);
 X=mouthWorldFour(j,glueFour(j,X,false));
 K=mouthWorldFour(j,glueFour(j,K,false));
 float speed=length(K.yzw);
 t=X.x;q=center(j)+X.yzw;kt=uRayMix==0.?-1.:K.x/speed;v=K.yzw/speed;scale*=speed*a.x*b.y;
 lastBank=j;lastPiece=piece;
}
void innerEntry(int m,inout int chart,inout vec3 q,inout vec3 v,inout float t,inout float kt,inout float scale){
 rayPair=m/2;
 vec4 X=glueFour(m,mouthLocalEvent(m,vec4(t,q)),true);
 vec4 K=glueFour(m,mouthLocalFour(m,vec4(kt,v)),true),a=uScaleMap[m];
 vec2 er=normalize(X.yz);float speed=length(K.yzw),s=uCut[m].x,k=kappa(m);
 q=vec3(-s*k*X.w*a.y,-s*HALFPI,atan(er.y,er.x));
 v=vec3(-s*k*K.w,s*dot(er,K.yz),dot(vec2(-er.y,er.x),K.yz))/speed;
 t=X.x*a.y+a.z;kt=uRayMix==0.?-1.:K.x/speed;scale*=a.x*speed;chart=3;
}
void flatExit(inout int chart,inout vec3 q,inout vec3 v,inout float t,inout float kt,inout float scale){
 float signFace=chart==1?1.:-1.;
 int m=2*rayPair+(uCut[2*rayPair].x==-signFace?0:1);
 float k=signFace*kappa(m);vec4 a=uScaleMap[m];
 vec4 X=mouthWorldFour(m,glueFour(m,vec4(t*a.x+a.w-mouthClock(m),a.x*vec3(q.xy,k*q.z)),false));X.yzw+=center(m);
 vec4 K=mouthWorldFour(m,glueFour(m,vec4(kt,v.xy,k*v.z),false));
 float speed=length(K.yzw);
 t=X.x;q=X.yzw;kt=uRayMix==0.?-1.:K.x/speed;v=K.yzw/speed;scale*=speed/a.x;
 chart=0;lastBank=m;lastPiece=3;
}
// The unfolded outgoing line is (-cosh u,e,sinh u). After j caps the
// axial rapidity is u-j eta; its transverse intercept is
// k^j r + e (a - k^j (a cosh(j eta)+T sinh(j eta)))/sinh(u-j eta).
// This is evaluated at the first rim crossing, never as a colour cutoff.
uniform vec4 uCapFlow;  // host+1, k, eta, slope span
uniform vec4 uCapTube;  // R,a, projected clearance required for markers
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
  float d=1.22+h,x=d*abs(e.x),r2=.095*.095-d*d*e.y*e.y;
  if(r2>h*h){
   float lo=x-sqrt(r2-h*h),top=h/k;
   float r=max(lo,min(1./k,(x*x-r2)/x));
   if(r2>top*top)r=min(r,x-sqrt(r2-top*top));
   if(lo<1./k)first=min(top,sqrt(max(0.,r2-(x-r)*(x-r))))/r;
  }
 }
 if(uCapTube.w>0.&&e.y>0.&&abs(e.x)<.18){
  vec2 origin=vec2(0.,1.35+h);
  first=max(first,plaqueSlope(e,origin,vec2(.19,.25),vec2(1.,0.),h,.012,k));
  float side=uCut[j].x;
  if(h/k>.012)for(int i=0;i<(j==0?3:10);i++){
   int idx=i+(j==0?0:3);
   vec4 bar=obj(uObjectCount,idx);
   vec2 f=vec2(side,1.),ax=obj(uObjectCount+1,idx).xy*f;
   first=max(first,plaqueSlope(e,origin+bar.xy*f,bar.zw,ax,h,.05,k));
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
 if(uCapTube.z+uCapTube.w>0.&&part==2){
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

// Certified empty coaxial cylinder. X -> k B(eta) X between cuts.
// Keep the transverse tangent fixed. In null coordinates one crossing
// multiplies E+dw by exp(-eta), and E-dw follows from the null constraint.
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
  if(dot(end,end)>k*k*R*R && (w-.095*R)*trans+dw*(1.1*R+h-length(r))<=0.)break;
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

void main(){
 lastBank=uCutContact.x;lastPiece=uCutContact.y;
  vec2 pixel=(2.*(gl_FragCoord.xy-uViewOrigin)-uResolution)/uResolution.x;
  vec3 n=normalize(vec3(pixel*uTanHalfFov,1.));
  vec4 past=-uCamU+n.x*uCamRight+n.y*uCamUp+n.z*uCamForward;
  float energy=-past.x;
  if(uCamU.x>32.){
    // Algebraically the SAME four-tetrad projection, without subtracting two
    // O(gamma) values to obtain an O(1/gamma) forward light-cone component.
    vec3 restN=unit(uCamRest*n),u=uCamU.yzw;
    float speed=safeLength(u),gamma=uCamU.x,small=1./(gamma+speed);
    vec3 axis=u/speed,diff=restN-axis;
    float oneMinusCos=.5*dot(diff,diff);
    vec3 transverse=restN-dot(restN,axis)*axis;
    energy=small+speed*oneMinusCos;
    past=vec4(-energy,transverse+(small-gamma*oneMinusCos)*axis);
  }
  // k = -(1-blend) U + n^i E_i. Its norm rises continuously from 0 to +1.
  past+=uRayMix*uCamU;energy=-past.x;
  if((uRayMix==0.&&!(energy>0.))||!finite3(past.yzw)||!finite1(past.x)) {outColor=vec4(1.,0.,1.,1.);return;}
  vec3 v=unit(past.yzw),q=uCamQ,p=vec3(0.);int chart=uCamChart;rayPair=uCamPair;
  float rayScale=safeLength(past.yzw),rayDT=past.x/rayScale,rayTime=uCamTime,sourceEnergy=1.;rayScale*=uInverseRuler;energyExponent=uRulerExponent;
  float axisK=uCamDev.x,axisPhi=uCamDev.y,axisSign=uCamDev.z;
  if(chart==3)p=v*rimScale(q);
  vec3 col=vec3(0.);bool done=false,failed=false,singular=false,unresolvedMouth=false;
  float lengthRay=0.,rimLength=0.,maxError=0.;int events=0,rimSteps=0,totalSteps=0,coneSteps=0;
  vec4 shadeK=vec4(0.);float shadeDistance=0.,shadeLength=0.;
  float L=HALFPI*uParams.z;
  bool traceStopped=false;
  for(int iter=0;iter<uBudget;iter++){
    normalizeEnergy(rayScale);
    if(iter>0&&chart==0&&stopTrace(-rayDT*rayScale)){nearestRow=-1;sourceEnergy=-rayDT*rayScale;done=true;traceStopped=true;totalSteps=iter;break;}
    totalSteps=iter+1;
    nearestRow=-1;nearestAttached=false;nearestReading=0.;nearestAttachedGlyph=0.;
    nearestPosition=nearestNormal=nearestDirection=vec3(0.);nearestAttachedU=vec4(0.);
    shadeK=vec4(0.);shadeDistance=shadeLength=0.;
 
    if(!finite3(q)||!finite3(v)||!finite3(p)||!finite1(rayTime)||!finite1(rayDT)||!finite1(rayScale)){failed=true;break;}
    if((chart==1||chart==2)&&uCut[2*rayPair].x!=0.){
        flatExit(chart,q,v,rayTime,rayDT,rayScale);lastBank=-1;continue;
      }
      int pgStepCount=1;float dt=FAR;vec4 Z=vec4(rayTime,q),frame=vec4(rayDT,v);
    if(chart==3){
       vec3 sc=pgStaticScale(q),kc=v/sc;
        if(abs(q.x)>=L-2.e-5*uParams.z&&q.x*kc.x>0.){q.x=sign(q.x)*L;lastBank=2*rayPair+(q.x>0.?1:0);lastPiece=4;throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,q.x>0.?1:0);events++;continue;}
        if(abs(q.y)>=HALFPI-2.e-6&&q.y*kc.y>0.){rimToFace(chart,q,v,sign(q.y));
          if(uCut[2*rayPair].x!=0.)flatExit(chart,q,v,rayTime,rayDT,rayScale);
          events++;continue;}
        vec3 Q,V;pgStaticTransit(q,v,rayDT,uBudget-iter,Q,V,dt,pgStepCount);
        Z=vec4(rayTime+rayDT*dt,Q);frame=vec4(rayDT,V);
        float err=abs(dot(frame.yzw,frame.yzw)-dot(v,v))/max(rayDT*rayDT+dot(v,v),1.e-10);maxError=max(maxError,err);
      }
    shadeK=frame;float ts=chart>=3?FAR:scene4(chart,q,shadeK.yzw,rayTime,shadeK.x);shadeDistance=ts;shadeLength=lengthRay;
    if(chart==0){
      mouthUnresolvedDistance=FAR;
      float tp=FAR;int hitMouth=0,cutPiece=0;
      for(int m=0;m<uMouthCount;m++){int piece;
      float tm=atlasHit(m,vec4(rayTime,q),vec4(rayDT,v),min(ts,tp),piece);
      if(tm<tp){tp=tm;hitMouth=m;cutPiece=piece;}}
      if(mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=min(ts,tp)){unresolvedMouth=true;break;}
      if(tp>=ts||tp>FAR*.5){
        if(nearestRow<0){col=sky(v);sourceEnergy=uRayMix==0.?-rayDT*rayScale:max(1.e-8,-rayDT*rayScale);}
        lengthRay+=ts<FAR*.5?ts:0.;done=true;break;
      }
      if(uDebug==8){vec4 E=mouthLocalEvent(hitMouth,vec4(rayTime+rayDT*tp,q+v*tp));outColor=vec4(tp,E.x,length(E.yz),E.w);return;}
      if(uDebug==9){outColor=vec4(1.,uParams.y,0.,float(hitMouth));return;}q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;
      lastBank=-1;lastPiece=0;
      bool batched=uCapFlow.x>0.&&advanceReturn(hitMouth,cutPiece,q,v,rayTime,rayScale);
      if(cutPiece==1||cutPiece==2||cutPiece==5){
        if(uRayMix>0.&&emptyLaps(hitMouth,cutPiece,vec4(rayTime,q),vec4(rayDT,v))){
          col=vec3(0.);sourceEnergy=1.;energyExponent=0.;nearestRow=-1;done=true;break;
        }
        if(!batched&&uRayMix==0.&&uLap.x>0.&&float(hitMouth+1)==uEmptyCone.x){
          int laps=advanceLaps(hitMouth,cutPiece,q,v,rayTime,rayDT,rayScale,lengthRay,min(96,uBudget-iter-1));
          events+=laps;
        }
        crossCut(hitMouth,cutPiece,q,v,rayTime,rayDT,rayScale);
        events++;continue;
      }
      if(cutPiece==3)innerEntry(hitMouth,chart,q,v,rayTime,rayDT,rayScale);
      else externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth,cutPiece==4);
      if(chart==3)p=v*rimScale(q);events++;
      // A disk is convex: if both endpoints lie strictly inside it, the entire
      // face segment misses the curved rim. Consume the same two budget steps.
      if((chart==1||chart==2)&&iter+1<uBudget&&abs(v.z)>1.e-12){
        float straight=max(((v.z>0.?L:-L)-q.z)/v.z,0.);vec3 end=q+v*straight;
        float innerRadius2=uParams.x*uParams.x*(1.-4.e-6);
        if(straight<FAR*.5&&dot(q.xy,q.xy)<innerRadius2&&dot(end.xy,end.xy)<innerRadius2&&emptyFaceSegment(chart,q,end)){
          q=end;lengthRay+=straight;rayTime+=rayDT*straight;
          throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,v.z>0.?1:0);events++;iter++;totalSteps=iter+1;
        }
      }
    }else if(chart==3){
      if(chart!=3&&ts<=dt){done=true;break;}
      q=Z.yzw;rayTime=Z.x;float speed=length(frame.yzw);if(!(speed>1.e-10)){failed=true;break;}v=frame.yzw/speed;rayDT=frame.x/speed;rayScale*=speed;lengthRay+=dt;rimLength+=dt;rimSteps+=pgStepCount;
      iter+=pgStepCount-1;totalSteps=iter+1;
    }else if(chart==1||chart==2){
      float faceExit=abs(v.z)>1.e-12?max(((v.z>0.?L:-L)-q.z)/v.z,0.):FAR;
      float aa=dot(v.xy,v.xy),bb=dot(q.xy,v.xy),cc=min(dot(q.xy,q.xy)-uParams.x*uParams.x,0.);
      float tr=aa>1.e-20?max((-bb+sqrt(max(bb*bb-aa*cc,0.)))/aa,0.):FAR;
      float dt=min(faceExit,tr);
      float bodyHit=ts;
      if(bodyHit<=dt){
        if(nearestRow<0){col=sky(v);sourceEnergy=uRayMix==0.?-rayDT*rayScale:max(1.e-8,-rayDT*rayScale);}
        lengthRay+=bodyHit;rayTime+=rayDT*bodyHit;done=true;break;
      }
      if(!finite1(dt)||dt>FAR*.5){failed=true;break;}
      if(tr<faceExit && abs(signedB(q.z+v.z*tr))<=uSingEps){singular=true;break;}
      q+=v*dt;lengthRay+=dt;rayTime+=rayDT*dt;
      if(faceExit<=tr)throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,v.z>0.?1:0);
      else{faceToRim(chart,q,v);p=v*rimScale(q);}events++;
    }
  }
  if(done&&nearestRow>=0)shadeObjectHit(shadeK,rayScale,shadeLength,shadeDistance,col,sourceEnergy);
  if(uDebug==10){
    float status=singular?1.:(unresolvedMouth?4.:(failed?3.:(done?0.:2.)));
    outColor=vec4(status==0.?log2(sourceEnergy)+energyExponent:0.,traceStopped?5.:status,float(totalSteps),float(nearestRow));return;
  }
  if(uDebug==6){outColor=vec4(rayTime,q);return;}
  if(uDebug==7){outColor=vec4(rayDT,v)*rayScale*exp2(energyExponent);return;}
  // Mutually exclusive visible statuses: unresolved singular / NaN / budget / complete.
  if(singular)col=vec3(1.,.48,.015);
  else if(unresolvedMouth)col=vec3(1.,.75,.04);
  else if(failed)col=vec3(1.,0.,1.);
  else if(!done){float pat=step(.5,fract((gl_FragCoord.x+gl_FragCoord.y)/9.));col=mix(vec3(.13,.018,.11),vec3(.42,.055,.23),pat);}
  else{
    col=mix(col,col*.65+vec3(.015,.22,.23),uTint*(1.-exp(-rimLength/max(uParams.x,.01))));
    if(uRadiometry>0.){
      vec3 unshifted=col;
      float D=exp2(-energyExponent)/sourceEnergy;
      if(uColorShift)col=shiftRGB(col,D);
      if(uDoppler)col*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);
      col=mix(unshifted,col,uRadiometry);
    }
  }
  if(uDebug==1&&!singular&&!unresolvedMouth&&!failed)col=vec3(float(rimSteps)/float(uBudget),float(events)/12.,done?.2:.8);
  if(uDebug==2&&!singular&&!unresolvedMouth&&!failed){float e=clamp((log(max(maxError,1.e-10))/log(10.)+8.)/6.,0.,1.);col=vec3(e,.45*(1.-e),1.-e);}
  if(uDebug==3&&done)col=.5+.5*unit(v);
  if(uDebug==4&&done)col=vec3(1.-exp(-lengthRay/max(uSceneScale*12.,.01)),float(events)/12.,float(coneSteps)/50.);
  if(uDebug==5){
    // Exact status: 0 OK, 1 unresolved singularity, 2 budget, 3 NaN, 4 unresolved grazing mouth.
    float status=singular?1.:(unresolvedMouth?4.:(failed?3.:(done?0.:2.)));
    outColor=vec4(status/255.,min(float(totalSteps),255.)/255.,min(float(coneSteps),255.)/255.,1.);return;
  }
  if(!finite3(col))col=vec3(1.,0.,1.);
  if(uDebug==0&&!singular&&!unresolvedMouth&&!failed)col=vec3(1.)-exp(-max(col,vec3(0.))*uExposure);
  vec3 rgb=pow(clamp(col,0.,1.),vec3(1./2.2));
  if(uDebug==0&&done&&!singular&&!unresolvedMouth&&!failed){
   rgb=displayCurve(rgb);
   float E=sourceEnergy*exp2(energyExponent),fade=frequencyFade(E);
   if(fade>0.){
      vec3 endpoint=vec3(E<1.?1.:0.);
      rgb=mix(rgb,endpoint,fade);
   }
  }
  outColor=vec4(rgb,1.);

}
